from unittest.mock import MagicMock, patch

import httpx
import pytest
from groq import APIConnectionError, APIStatusError

import config
from llm_client import with_retry


def api_error(status):
	response = httpx.Response(status, request=httpx.Request("POST", "http://test"))
	return APIStatusError("refus", response=response, body=None)


@pytest.mark.parametrize("status", config.RATE_LIMIT_CODES)
@patch("llm_client.time.sleep")
def test_rate_limit_is_retried(sleep, status):
	request = MagicMock(side_effect=[api_error(status), "réponse"])

	assert with_retry(request) == "réponse"
	sleep.assert_called_once_with(config.RETRY_WAIT_SECONDS)


@patch("llm_client.time.sleep")
def test_lost_connection_is_retried(sleep):
	error = APIConnectionError(request=httpx.Request("POST", "http://test"))
	request = MagicMock(side_effect=[error, "réponse"])

	assert with_retry(request) == "réponse"
	sleep.assert_called_once_with(config.RETRY_WAIT_SECONDS)


@patch("llm_client.time.sleep")
def test_gives_up_after_the_last_attempt(sleep):
	request = MagicMock(side_effect=api_error(413))

	with pytest.raises(APIStatusError):
		with_retry(request)

	assert request.call_count == config.MAX_ATTEMPTS
	assert sleep.call_count == config.MAX_ATTEMPTS - 1


@patch("llm_client.time.sleep")
def test_other_errors_are_not_retried(sleep):
	request = MagicMock(side_effect=api_error(400))

	with pytest.raises(APIStatusError):
		with_retry(request)

	assert request.call_count == 1
	sleep.assert_not_called()
