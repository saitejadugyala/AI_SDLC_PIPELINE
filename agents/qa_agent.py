from rag.rag_ingest import query_kb  # Assuming rag_ingest provides query_kb


def query_aml_knowledge_base(query, max_results=5):
    """
    Query the AML knowledge base using the RAG framework.

    Args:
        query (str): The query string from the user.
        max_results (int): Maximum number of relevant chunks to retrieve.

    Returns:
        list of dict: Retrieved knowledge base documents relevant to the AML query.
    """
    # Perform the knowledge base query through existing rag query method,
    # specifying AML domain or chunking as needed.
    results = query_kb(query, domain='aml', max_results=max_results)
    return results


def augment_response_with_aml_data(response_text, aml_kb_results):
    """
    Augment the existing response text by integrating AML knowledge base data.

    Args:
        response_text (str): The original response generated.
        aml_kb_results (list of dict): Retrieved AML knowledge base documents.

    Returns:
        str: Augmented response including AML knowledge insights.
    """
    if not aml_kb_results:
        return response_text

    aml_context = "\n\n--- AML Knowledge Base Context ---\n"
    for result in aml_kb_results:
        # Each result might contain chunk text or metadata
        aml_context += f"- {result.get('text', '')}\n"

    return response_text + aml_context
