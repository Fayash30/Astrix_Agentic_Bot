
import unittest

from unittest.mock import patch, MagicMock

import os

os.environ["DATABASE_BACKEND"] = "sqlite"
os.environ["ASTRIX_MEMORY_DB"] = ":memory:"

from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from evaluation.baseline import ask_baseline


class TestTraditionalRAG(unittest.TestCase):

    def setUp(self):
        self.retriever_patch = patch(
            "evaluation.baseline.get_retriever"
        )

        self.llm_patch = patch(
            "evaluation.baseline.llm"
        )

        self.get_retriever = self.retriever_patch.start()
        self.get_llm = self.llm_patch.start()

        self.addCleanup(self.retriever_patch.stop)
        self.addCleanup(self.llm_patch.stop)

        self.retriever = MagicMock()
        self.model = MagicMock()

        self.get_retriever.return_value = self.retriever
        self.get_llm.return_value = self.model

        self.retriever.invoke.return_value = [
            Document(
                page_content="Use NovaSecure VPN.",
                metadata={
                    "source": "company_it_handbook.md"
                },
            )
        ]

        self.model.invoke.return_value = AIMessage(
            content="Use NovaSecure VPN."
        )

    def test_single_retrieval(self):
        ask_baseline("Which VPN should I use?")

        self.retriever.invoke.assert_called_once_with(
            "Which VPN should I use?"
        )

    def test_single_llm_call(self):
        ask_baseline("Which VPN should I use?")

        self.model.invoke.assert_called_once()

    def test_answer_extraction(self):
        result = ask_baseline("Which VPN should I use?")

        self.assertEqual(
            result["answer"],
            "Use NovaSecure VPN.",
        )

    def test_evidence_preserved(self):
        result = ask_baseline("Which VPN should I use?")

        self.assertIn(
            "Use NovaSecure VPN.",
            result["retrieved_evidence"],
        )

    def test_source_preserved(self):
        result = ask_baseline("Which VPN should I use?")

        self.assertEqual(
            result["retrieved_sources"],
            ["company_it_handbook.md"],
        )

    def test_empty_retrieval(self):
        self.retriever.invoke.return_value = []

        self.model.invoke.return_value = AIMessage(
            content="The requested information is unavailable."
        )

        result = ask_baseline(
            "What is the internal VPN gateway IP?"
        )

        self.assertEqual(result["kb_docs"], [])
        self.assertEqual(result["retrieved_evidence"], "")
        self.assertTrue(result["answer"])

    def test_no_conversation_history(self):
        ask_baseline("Which VPN should I use?")
        ask_baseline("Where can I download it?")

        second_prompt = (
            self.model.invoke.call_args.args[0]
        )

        self.assertNotIn(
            "Which VPN should I use?",
            second_prompt,
        )

    def test_retrieval_failure_propagates(self):
        self.retriever.invoke.side_effect = RuntimeError(
            "Retrieval unavailable"
        )

        with self.assertRaises(RuntimeError):
            ask_baseline("Which VPN should I use?")

        self.model.invoke.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
