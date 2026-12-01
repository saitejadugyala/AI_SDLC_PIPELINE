from flask import Blueprint, request, jsonify
from rag.rag_ingest import ingest_aml_data
from rag.ast_chunker import chunk_aml_document
from rag.rag_query import aml_query

agent_bp = Blueprint('agent', __name__)


def handle_aml_query_request():
    # Validate and sanitize input parameters from request
    user_query = request.form.get('query', '').strip()
    if not user_query:
        return jsonify({'error': 'Query parameter is required'}), 400

    # Optionally, extract other metadata from request if needed
    # e.g., user_id, session_id for logging or personalization

    # Perform AML-specific RAG query
    try:
        response = aml_query(user_query)
    except Exception as ex:
        return jsonify({'error': f'Failed to process AML query: {str(ex)}'}), 500

    return jsonify({'response': response})


def dispatch_aml_rag_response():
    # This endpoint could be used to trigger ingestion and chunking
    # for AML documents into the system when new data arrives.

    if request.method != 'POST':
        return jsonify({'error': 'POST method required'}), 405

    # Validate and sanitize input data
    aml_data = request.form.get('aml_data', '').strip()
    if not aml_data:
        return jsonify({'error': 'aml_data parameter is required'}), 400

    try:
        # Ingest AML data
        ingest_aml_data(aml_data)

        # Chunk AML documents after ingestion
        chunk_aml_document()

    except Exception as ex:
        return jsonify({'error': f'Failed to ingest or chunk AML data: {str(ex)}'}), 500

    return jsonify({'status': 'AML data ingested and chunked successfully'})


agent_bp.add_url_rule('/aml_query', view_func=handle_aml_query_request, methods=['POST'])
agent_bp.add_url_rule('/aml_rag_dispatch', view_func=dispatch_aml_rag_response, methods=['POST'])
