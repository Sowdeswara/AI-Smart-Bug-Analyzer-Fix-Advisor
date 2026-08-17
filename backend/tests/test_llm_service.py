import os
import unittest
from unittest.mock import patch

from config import settings
from services.llm_service import (
    get_configured_provider,
    is_llm_configured,
    generate_completion,
)

class TestLLMService(unittest.TestCase):
    def setUp(self):
        self.original_provider = settings.LLM_PROVIDER
        self.original_gemini = settings.GEMINI_API_KEY
        self.original_openai = settings.OPENAI_API_KEY
        self.original_xai = settings.XAI_API_KEY
        
        settings.LLM_PROVIDER = "auto"
        settings.GEMINI_API_KEY = None
        settings.OPENAI_API_KEY = None
        settings.XAI_API_KEY = None

    def tearDown(self):
        settings.LLM_PROVIDER = self.original_provider
        settings.GEMINI_API_KEY = self.original_gemini
        settings.OPENAI_API_KEY = self.original_openai
        settings.XAI_API_KEY = self.original_xai

    def test_provider_selection_gemini(self):
        settings.LLM_PROVIDER = "gemini"
        settings.GEMINI_API_KEY = "mock_gemini_key"
        self.assertEqual(get_configured_provider(), "gemini")
        self.assertTrue(is_llm_configured())

    def test_provider_selection_xai(self):
        settings.LLM_PROVIDER = "xai"
        settings.XAI_API_KEY = "mock_xai_key"
        self.assertEqual(get_configured_provider(), "xai")
        self.assertTrue(is_llm_configured())

    def test_provider_selection_auto_xai(self):
        settings.LLM_PROVIDER = "auto"
        settings.XAI_API_KEY = "mock_xai_key"
        self.assertEqual(get_configured_provider(), "xai")

    def test_provider_selection_none(self):
        settings.LLM_PROVIDER = "auto"
        self.assertEqual(get_configured_provider(), "none")
        self.assertFalse(is_llm_configured())

    @patch("services.llm_service._call_gemini")
    def test_generate_completion_routes_to_gemini(self, mock_call_gemini):
        settings.LLM_PROVIDER = "gemini"
        settings.GEMINI_API_KEY = "mock_gemini_key"
        mock_call_gemini.return_value = "gemini_response"
        
        res = generate_completion("test prompt")
        self.assertEqual(res, "gemini_response")
        mock_call_gemini.assert_called_once()

    @patch("services.llm_service._call_xai")
    def test_generate_completion_routes_to_xai(self, mock_call_xai):
        settings.LLM_PROVIDER = "xai"
        settings.XAI_API_KEY = "mock_xai_key"
        mock_call_xai.return_value = "xai_response"
        
        res = generate_completion("test prompt")
        self.assertEqual(res, "xai_response")
        mock_call_xai.assert_called_once()

    def test_generate_completion_fallback_when_none(self):
        settings.LLM_PROVIDER = "auto"
        res = generate_completion("test prompt")
        self.assertIsNone(res)

    @patch("services.llm_service._call_xai")
    def test_generate_completion_fallback_on_api_failure(self, mock_call_xai):
        settings.LLM_PROVIDER = "xai"
        settings.XAI_API_KEY = "mock_xai_key"
        mock_call_xai.side_effect = Exception("API timeout")
        
        res = generate_completion("test prompt")
        self.assertIsNone(res)

if __name__ == "__main__":
    unittest.main()
