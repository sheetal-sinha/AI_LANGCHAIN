import os
import operator
from datetime import datetime
from typing import Optional, List, Dict, Annotated

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from fpdf import FPDF
import gradio as gr

from langchain_community.tools.tavily_search import TavilySearchResults
from langchain_groq import ChatGroq
from langchain_core.runnables import Runnable, RunnableLambda
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, START, END

# Load environment variables
load_dotenv()

# Reducer for last value wins
last_value_reducer = lambda x, y: y

class LegalAssistantState(BaseModel):
    """
    Defines the unified state of the legal research workflow.
    Tracks user input, workflow stages, search queries, detailed results,
    individual reports, and the final combined legal research report.
    """
    # === User inputs ===
    jurisdiction: Annotated[str, last_value_reducer] = Field(
        ..., description="Jurisdiction or legal system relevant to the query."
    )
    legal_topic: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Main legal area or topic of interest (e.g., contract law, intellectual property)."
    )
    keywords: Annotated[List[str], last_value_reducer] = Field(
        default_factory=list, description="List of keywords or legal concepts to focus the research."
    )
    case_details: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Optional case description or background information."
    )
    reference_documents: Annotated[Optional[List[str]], last_value_reducer] = Field(
        default_factory=list, description="List of reference document URLs or file paths."
    )

    # === Workflow stage ===
    stage: Annotated[str, last_value_reducer] = Field(
        "initialized", description="Current stage of the legal research process."
    )

    # === Search queries ===
    law_query: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Search query string for laws and regulations."
    )
    case_query: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Search query string for relevant case precedents."
    )
    template_query: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Search query string for legal document templates."
    )

    # === Search results ===
    law_results: Annotated[Optional[List[Dict]], operator.add] = Field(
        default_factory=list,
        description="List of retrieved laws and regulations with details and sources."
    )
    case_results: Annotated[Optional[List[Dict]], operator.add] = Field(
        default_factory=list,
        description="List of case precedents with summaries and citations."
    )
    template_results: Annotated[Optional[List[Dict]], operator.add] = Field(
        default_factory=list,
        description="List of legal document templates with examples and formats."
    )

    # === Individual reports ===
    law_report: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Generated report summarizing applicable laws and regulations."
    )
    case_report: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Generated report summarizing relevant case precedents."
    )
    template_report: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Generated report summarizing document templates and their uses."
    )

    # === Final report ===
    legal_research_report: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Final consolidated legal research output."
    )

    pdf_path: Annotated[Optional[str], last_value_reducer] = Field(
        None, description="Filesystem path to the final generated PDF report."
    )

    class Config:
        str_strip_whitespace = True
        arbitrary_types_allowed = True


def validate_input(state: LegalAssistantState) -> LegalAssistantState:
    """
    Validates the integrity of the legal assistant inputs.
    Checks required fields, reasonable formats, and consistency.
    """
    errors = []

    # Jurisdiction must not be empty
    if not state.jurisdiction or not state.jurisdiction.strip():
        errors.append("Jurisdiction must not be empty.")

    # Legal topic must not be empty
    if not state.legal_topic or not state.legal_topic.strip():
        errors.append("Legal topic must not be empty.")

    # Keywords must contain at least one valid entry
    if not state.keywords or not any(k.strip() for k in state.keywords):
        errors.append("At least one keyword must be provided.")

    # Case details must not be empty if specified
    if state.case_details is not None:
        if not state.case_details.strip():
            errors.append("Case details must not be empty if specified.")

    # Reference documents must be valid if provided
    if state.reference_documents:
        for doc in state.reference_documents:
            if not doc.strip():
                errors.append("Reference documents must not contain empty entries.")

    # Final validation
    if errors:
        raise ValueError(f"Validation errors: {errors}")

    return state.model_copy(update={"stage": "validated"})


def law_search(state: LegalAssistantState) -> LegalAssistantState:
    """
    Searches for laws and regulations based on the user's preferences.
    Uses TavilySearchResults to perform a real-time web search.
    Focuses exclusively on legal statutes, regulations, and official guidelines.
    """
    tavily_search = TavilySearchResults(max_results=10)

    # Build query specifically for laws and regulations
    query_parts = [f"Laws and regulations in {state.jurisdiction}"]
    if state.legal_topic:
        query_parts.append(f"about {state.legal_topic}")
    if state.keywords:
        query_parts.append("containing keywords: " + ", ".join(state.keywords))
    if state.reference_documents:
        query_parts.append("referencing documents: " + ", ".join(state.reference_documents))

    query = ", ".join(query_parts)

    try:
        raw_results = tavily_search.invoke({"query": query}) or []
        if isinstance(raw_results, str):
            import json
            try:
                results = json.loads(raw_results)
            except Exception:
                results = [{"content": raw_results}]
        else:
            results = raw_results
    except Exception as e:
        print(f"Error invoking Tavily Law Search: {e}")
        results = []

    return state.model_copy(update={
        "law_query": query,
        "law_results": results,
        "stage": "law_search_completed"
    })


def generate_law_report(state: LegalAssistantState) -> LegalAssistantState:
    """
    Generates a detailed legal report summarizing laws and regulations
    retrieved from the law_search node. Uses the top 5 results from law_results.
    """
    # Take the top 5 law results for analysis
    law_items = state.law_results[:5] if state.law_results else []

    # Build the LLM prompt including user inputs and top law results
    prompt = f"""
You are an expert legal advisor. Your task is to summarize applicable laws and regulations
retrieved in a legal research process.

Jurisdiction: {state.jurisdiction}
Legal topic: {state.legal_topic}
Keywords: {', '.join(state.keywords) if state.keywords else 'None'}

Here are the top legal resources found:
{law_items}

Please produce a structured report that:
- Summarizes the main points of each law or regulation
- Highlights relevance and applicability
- Lists any pros, cons, or important considerations
- Recommends the top 2-3 most useful laws for the given topic
"""

    # Initialize the LLM
    llm = ChatGroq(
        model_name="llama-3.3-70b-versatile",
        temperature=0.1,
        model_kwargs={"top_p": 0.5, "seed": 42}
    )

    # Generate the report
    response = llm.invoke(prompt)

    # Update state with the generated report and advance workflow stage
    return state.model_copy(update={
        "law_report": response.content,
        "stage": "law_report_generated"
    })


def case_search(state: LegalAssistantState) -> LegalAssistantState:
    """
    Searches for relevant case law and judicial precedents.
    Uses TavilySearchResults for real-time retrieval.
    Focuses on past judicial decisions, case summaries, and legal arguments.
    """
    tavily_search = TavilySearchResults(max_results=10)

    # Build query specifically for case precedents
    query_parts = [f"Judicial precedents in {state.jurisdiction}"]
    if state.legal_topic:
        query_parts.append(f"related to {state.legal_topic}")
    if state.keywords:
        query_parts.append("mentioning keywords: " + ", ".join(state.keywords))
    if state.case_details:
        query_parts.append("case details: " + state.case_details)
    if state.reference_documents:
        query_parts.append("referencing documents: " + ", ".join(state.reference_documents))

    query = ", ".join(query_parts)

    try:
        raw_results = tavily_search.invoke({"query": query}) or []
        if isinstance(raw_results, str):
            import json
            try:
                results = json.loads(raw_results)
            except Exception:
                results = [{"content": raw_results}]
        else:
            results = raw_results
    except Exception as e:
        print(f"Error invoking Tavily Case Search: {e}")
        results = []

    return state.model_copy(update={
        "case_query": query,
        "case_results": results,
        "stage": "case_search_completed"
    })


def generate_case_report(state: LegalAssistantState) -> LegalAssistantState:
    """
    Generates a detailed legal report summarizing relevant case precedents
    retrieved from the case_search node, using the top 5 results from case_results.
    """
    # Take the top 5 case results for analysis
    case_items = state.case_results[:5] if state.case_results else []

    # Construct the LLM prompt
    prompt = f"""
You are an expert legal advisor. Your task is to summarize relevant case precedents
found during a legal research process.

Jurisdiction: {state.jurisdiction}
Legal topic: {state.legal_topic}
Keywords: {', '.join(state.keywords) if state.keywords else 'None'}
Case details: {state.case_details or 'None'}

Here are the top case precedents found:
{case_items}

Please produce a structured report that:
- Summarizes the main points of each case
- Highlights relevance and applicability to the user's scenario
- Lists any pros, cons, or notable legal considerations
- Recommends the top 2-3 most influential cases
"""

    # Initialize the LLM
    llm = ChatGroq(
        model_name="llama-3.3-70b-versatile",
        temperature=0.1,
        model_kwargs={"top_p": 0.5, "seed": 42}
    )

    # Generate the case report
    response = llm.invoke(prompt)

    # Update state with the generated report and advance workflow stage
    return state.model_copy(update={
        "case_report": response.content,
        "stage": "case_report_generated"
    })


def template_search(state: LegalAssistantState) -> LegalAssistantState:
    """
    Searches for legal document templates relevant to the user's case.
    Uses TavilySearchResults for real-time search.
    Focuses on templates, forms, or standard legal document examples.
    """
    tavily_search = TavilySearchResults(max_results=10)

    # Build query specifically for legal document templates
    query_parts = [f"Legal document templates in {state.jurisdiction}"]

    if state.legal_topic:
        query_parts.append(f"related to {state.legal_topic}")

    if state.keywords:
        query_parts.append("containing keywords: " + ", ".join(state.keywords))

    if state.reference_documents:
        query_parts.append("based on documents: " + ", ".join(state.reference_documents))

    query = ", ".join(query_parts)

    try:
        raw_results = tavily_search.invoke({"query": query}) or []
        if isinstance(raw_results, str):
            import json
            try:
                results = json.loads(raw_results)
            except Exception:
                results = [{"content": raw_results}]
        else:
            results = raw_results
    except Exception as e:
        print(f"Error invoking Tavily Template Search: {e}")
        results = []

    # Update state with results and advance stage
    return state.model_copy(update={
        "template_query": query,
        "template_results": results,
        "stage": "template_search_completed"
    })


def generate_template_report(state: LegalAssistantState) -> LegalAssistantState:
    """
    Generates a detailed report summarizing legal document templates
    retrieved from the template_search node.
    """
    # Limit to the top 5 template results
    template_items = state.template_results[:5] if state.template_results else []

    # Construct the prompt for the LLM
    prompt = f"""
You are an expert legal advisor assisting a user in summarizing legal document templates.

Jurisdiction: {state.jurisdiction}
Legal topic: {state.legal_topic}
Keywords: {', '.join(state.keywords) if state.keywords else 'None'}

Here are the top document templates found:
{template_items}

Please:
- Summarize the purpose and content of each template
- Highlight suitability and applicability to the user's case
- Note any special considerations or legal requirements
- Recommend the top 2-3 most useful templates
- Provide a clear, structured report suitable for legal reference
"""

    # Initialize the LLM with deterministic settings
    llm = ChatGroq(
        model_name="llama-3.3-70b-versatile",
        temperature=0.1,
        model_kwargs={"top_p": 0.5, "seed": 42}
    )

    # Invoke the model to generate the template report
    response = llm.invoke(prompt)

    # Update the state with the generated report and advance the workflow stage
    return state.model_copy(update={
        "template_report": response.content,
        "stage": "template_report_generated"
    })


def combine_reports_and_generate_final_report(state: LegalAssistantState) -> LegalAssistantState:
    """
    Combines the law, case, and template reports into a single,
    comprehensive legal research report.
    """
    prompt = f"""
You are an expert legal advisor.

Your goal is to combine the findings from laws and regulations, relevant case precedents, and legal document templates into a clear, structured, and actionable legal research report.

--- USER INPUTS ---
Jurisdiction: {state.jurisdiction}
Legal topic: {state.legal_topic}
Keywords: {', '.join(state.keywords) if state.keywords else 'None'}
Reference documents: {', '.join(state.reference_documents) if state.reference_documents else 'None'}
Case details: {state.case_details or 'None'}

--- LAW REPORT ---
{state.law_report or 'No law report available.'}

--- CASE REPORT ---
{state.case_report or 'No case report available.'}

--- TEMPLATE REPORT ---
{state.template_report or 'No template report available.'}

Instructions:
1. Analyze these reports holistically.
2. Provide a structured report that includes:
   - Key findings from laws and regulations
   - Important case precedents and their applicability
   - Recommended legal document templates
3. Highlight practical recommendations or next steps.
4. Keep the tone professional, clear, and precise.
5. Include a "Summary of Sources" if any links or references are mentioned.
6. Make the report actionable and suitable for legal decision-making.

At the end:
✅ Ensure clarity and coherence.
✅ Emphasize any risks, caveats, or important considerations.
"""

    llm = ChatGroq(
        model_name="llama-3.3-70b-versatile",
        temperature=0.1,
        model_kwargs={"top_p": 0.5, "seed": 1337}
    )

    response = llm.invoke(prompt)

    return state.model_copy(update={
        "legal_research_report": response.content,
        "stage": "final_report_generated"
    })


def generate_pdf_report(state: LegalAssistantState) -> LegalAssistantState:
    """
    Generates a PDF report combining all available sections:
    - Law Report
    - Case Report
    - Template Report
    - Final Legal Research Report
    """
    if not any([
        state.law_report,
        state.case_report,
        state.template_report,
        state.legal_research_report
    ]):
        print("No reports available to generate the PDF.")
        return state

    output_dir = "./reports"
    os.makedirs(output_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"legal_research_report_{timestamp}.pdf"
    filepath = os.path.join(output_dir, filename)

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    pdf.set_font("Arial", size=12)

    def add_section(title: str, content: str):
        if content:
            safe_title = title.encode("latin-1", errors="ignore").decode("latin-1")
            safe_text = content.encode("latin-1", errors="ignore").decode("latin-1")
            pdf.set_font("Arial", style="B", size=14)
            pdf.cell(0, 10, safe_title, ln=True)
            pdf.ln(2)
            pdf.set_font("Arial", size=12)
            for line in safe_text.split("\n"):
                pdf.multi_cell(0, 10, line)
            pdf.ln(5)

    # 📄 Add each section if available
    add_section("Law Report", state.law_report)
    add_section("Case Report", state.case_report)
    add_section("Template Report", state.template_report)
    add_section("Final Legal Research Report", state.legal_research_report)

    pdf.output(filepath)
    print(f"PDF report generated at: {filepath}")

    return state.model_copy(update={
        "pdf_path": filepath,
        "stage": "report_saved"
    })


def build_legal_research_graph() -> Runnable:
    """
    Defines the agentic workflow graph for the Legal Research POC.
    """
    builder = StateGraph(LegalAssistantState)

    builder.add_node("validate_input", RunnableLambda(validate_input))

    builder.add_node("law_search", RunnableLambda(law_search))
    builder.add_node("case_search", RunnableLambda(case_search))
    builder.add_node("template_search", RunnableLambda(template_search))

    builder.add_node("generate_law_report", RunnableLambda(generate_law_report))
    builder.add_node("generate_case_report", RunnableLambda(generate_case_report))
    builder.add_node("generate_template_report", RunnableLambda(generate_template_report))

    builder.add_node(
        "combine_reports_and_generate_final_report",
        RunnableLambda(combine_reports_and_generate_final_report)
    )

    builder.add_node("generate_pdf_report", RunnableLambda(generate_pdf_report))

    builder.set_entry_point("validate_input")

    builder.add_edge("validate_input", "law_search")
    builder.add_edge("validate_input", "case_search")
    builder.add_edge("validate_input", "template_search")

    builder.add_edge("law_search", "generate_law_report")
    builder.add_edge("case_search", "generate_case_report")
    builder.add_edge("template_search", "generate_template_report")

    builder.add_edge("generate_law_report", "combine_reports_and_generate_final_report")
    builder.add_edge("generate_case_report", "combine_reports_and_generate_final_report")
    builder.add_edge("generate_template_report", "combine_reports_and_generate_final_report")

    builder.add_edge("combine_reports_and_generate_final_report", "generate_pdf_report")
    builder.add_edge("generate_pdf_report", END)

    return builder.compile()


def run_legal_assistant(jurisdiction, legal_topic, keywords, reference_documents, case_details):
    try:
        yield "⏳ Step 1/5: Initializing state and validating inputs...", "", None
        
        state = LegalAssistantState(
            jurisdiction=jurisdiction.strip(),
            legal_topic=legal_topic.strip() if legal_topic else None,
            keywords=[kw.strip() for kw in keywords.split(",")] if keywords else [],
            reference_documents=[doc.strip() for doc in reference_documents.split(",")] if reference_documents else [],
            case_details=case_details.strip() if case_details else None,
            stage="initialized"
        )

        try:
            state = validate_input(state)
        except ValueError as val_err:
            yield f"❌ Validation Error: {str(val_err)}", "", None
            return

        yield "⏳ Step 2/5: Executing parallel Web Searches (Laws, Court Precedents, Document Templates)...", "", None

        graph = build_legal_research_graph()
        final_state = state
        
        # Use stream to show current execution status
        for event in graph.stream(state, stream_mode="values"):
            # event is the state dictionary at the current step
            current_stage = event.stage if hasattr(event, "stage") else event.get("stage", "running")
            stage_messages = {
                "initialized": "Initializing assistant...",
                "validated": "Input validation complete.",
                "law_search_completed": "Completed law & regulation search.",
                "case_search_completed": "Completed relevant judicial precedent search.",
                "template_search_completed": "Completed legal document templates search.",
                "law_report_generated": "Summarized legislation findings.",
                "case_report_generated": "Analyzed court precedents.",
                "template_report_generated": "Created document template recommendations.",
                "final_report_generated": "Combining findings into final report...",
                "report_saved": "Consolidating final PDF report..."
            }
            msg = stage_messages.get(current_stage, f"Running: {current_stage}")
            yield f"⏳ Working... {msg}", "", None
            final_state = event

        report = final_state.legal_research_report if hasattr(final_state, "legal_research_report") else final_state.get("legal_research_report")
        pdf_path = final_state.pdf_path if hasattr(final_state, "pdf_path") else final_state.get("pdf_path")
        
        if not report:
            report = "⚖️ No legal research report generated."
            
        yield "✅ Legal research completed successfully!", report, pdf_path

    except Exception as e:
        yield f"❌ System Error: {str(e)}", f"Error details: {str(e)}", None


# Custom CSS for a professional, legal-themed dark layout
css = """
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;700&display=swap');

.gradio-container {
    font-family: 'Outfit', sans-serif !important;
}

.header-box {
    text-align: center;
    margin-bottom: 2rem;
    padding: 2rem;
    background: linear-gradient(135deg, #111b2d 0%, #080d16 100%);
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.08);
}

.header-box h1 {
    font-size: 2.8rem;
    font-weight: 700;
    color: #e5c158 !important;
    margin: 0;
    letter-spacing: -0.5px;
    text-shadow: 0 4px 12px rgba(229, 193, 88, 0.2);
}

.header-box p {
    color: #a0aec0;
    margin-top: 0.5rem;
    font-size: 1.1rem;
}

.card-box {
    background: rgba(255, 255, 255, 0.02) !important;
    border-radius: 16px !important;
    border: 1px solid rgba(255, 255, 255, 0.06) !important;
    padding: 1.5rem !important;
}

.submit-btn {
    background: linear-gradient(135deg, #e5c158 0%, #c99a2c 100%) !important;
    color: #080d16 !important;
    font-weight: 600 !important;
    border: none !important;
    box-shadow: 0 4px 15px rgba(229, 193, 88, 0.3) !important;
    transition: all 0.3s ease !important;
}

.submit-btn:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 20px rgba(229, 193, 88, 0.4) !important;
}

.clear-btn {
    background: transparent !important;
    color: #a0aec0 !important;
    border: 1px solid rgba(255, 255, 255, 0.15) !important;
    transition: all 0.3s ease !important;
}

.clear-btn:hover {
    background: rgba(255, 255, 255, 0.05) !important;
    color: #fff !important;
}

.status-box {
    background: rgba(229, 193, 88, 0.05) !important;
    border: 1px solid rgba(229, 193, 88, 0.15) !important;
    border-radius: 8px !important;
    padding: 1rem !important;
    margin-bottom: 1.5rem !important;
    color: #e5c158 !important;
}
"""

with gr.Blocks() as demo:
    gr.HTML("""
        <div class="header-box">
            <h1>⚖️ LangGraph Legal Assistant 🏛️</h1>
            <p>Professional multi-agent framework for automated legal research & document synthesis</p>
        </div>
    """)
    
    with gr.Row():
        # Inputs Column
        with gr.Column(scale=1):
            gr.Markdown("### 📥 Input Case Parameters", elem_classes="card-box-header")
            with gr.Group(elem_classes="card-box"):
                jurisdiction = gr.Textbox(
                    label="🌎 Jurisdiction (e.g., California, Spain)",
                    placeholder="Enter state or country...",
                    value="California"
                )
                legal_topic = gr.Textbox(
                    label="⚖️ Legal Topic",
                    placeholder="e.g., Tenant Rights and Security Deposits...",
                    value="Tenant Rights and Security Deposits"
                )
                keywords = gr.Textbox(
                    label="📝 Keywords (comma-separated)",
                    placeholder="Enter keywords...",
                    value="security deposit return, California Civil Code 1950.5, landlord dispute"
                )
                case_details = gr.Textbox(
                    label="🗂️ Case Details (optional)",
                    placeholder="Describe specific details of the incident or conflict...",
                    lines=4,
                    value="Landlord did not return the $2,000 security deposit within 21 days after vacating the apartment, and has ignored all follow-up emails."
                )
                reference_documents = gr.Textbox(
                    label="📄 Reference Documents (comma-separated, optional)",
                    placeholder="List relevant reference documents..."
                )
            
            with gr.Row():
                clear_btn = gr.Button("Clear inputs", elem_classes="clear-btn")
                submit_btn = gr.Button("Generate Report", elem_classes="submit-btn")
                
        # Outputs Column
        with gr.Column(scale=1):
            gr.Markdown("### 📤 Output & Progress")
            status_box = gr.Markdown("🟢 System ready. Click **Generate Report** to start the research agents.", elem_classes="status-box")
            
            with gr.Tabs():
                with gr.Tab("📋 Advisory Report"):
                    report_box = gr.Markdown(
                        "The final legal research report will be displayed here in Markdown format once the LangGraph workflow finishes."
                    )
                with gr.Tab("📄 PDF Document"):
                    pdf_box = gr.File(label="Download Generated Report PDF", interactive=False)

    # Click actions
    def clear_fields():
        return "", "", "", "", "", "🟢 System ready.", "", None

    clear_btn.click(
        fn=clear_fields,
        outputs=[jurisdiction, legal_topic, keywords, case_details, reference_documents, status_box, report_box, pdf_box]
    )

    submit_btn.click(
        fn=run_legal_assistant,
        inputs=[jurisdiction, legal_topic, keywords, reference_documents, case_details],
        outputs=[status_box, report_box, pdf_box]
    )

if __name__ == "__main__":
    demo.launch(
        server_name="127.0.0.1", 
        share=False, 
        theme=gr.themes.Soft(primary_hue="amber", neutral_hue="slate"), 
        css=css
    )
