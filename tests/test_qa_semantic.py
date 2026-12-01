import time
import pytest

from rag.rag_imports import get_aml_qa_agent  # hypothetical import for test

@pytest.fixture(scope="module")
def aml_qa_agent():
    """Fixture to initialize the AML QA agent for testing."""
    agent = get_aml_qa_agent()
    yield agent


def test_aml_query_response_accuracy(aml_qa_agent):
    """
    Test that the AML QA agent returns accurate and relevant responses
    for AML domain-specific queries.
    """
    query = "What are common indicators of money laundering in banking transactions?"
    response = aml_qa_agent.query(query)

    assert response is not None, "Response should not be None"
    assert isinstance(response, str), "Response should be a string"
    assert len(response) > 50, "Response should provide a detailed answer"
    assert "money laundering" in response.lower(), "Response should mention 'money laundering'"
    assert any(keyword in response.lower() for keyword in ["transactions", "indicators", "banking"]), \
        "Response should mention AML-related terms"


def test_aml_query_performance(aml_qa_agent):
    """
    Test that the AML QA agent responds within a reasonable performance threshold.
    """
    query = "Describe the AML compliance regulations applicable to international wire transfers."
    start_time = time.time()
    response = aml_qa_agent.query(query)
    end_time = time.time()

    elapsed_time = end_time - start_time

    assert response is not None, "Response should not be None"
    assert elapsed_time < 5, f"Response took too long: {elapsed_time} seconds"
