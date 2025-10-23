#!/usr/bin/env python3
"""
AI Agent HTTP Client - Makes streaming requests to third AI agent

This script handles HTTP requests to AI agents with BearAuth authentication,
response streaming, automatic retry logic, and report saving.
"""

import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator, List, Optional

import requests


class AIAgentClient:
    """Client for making streaming requests to AI agents with BearAuth."""

    def __init__(self, base_url: str, bear_token: str, max_retries: int = 3):
        """
        Initialize the AI agent client.

        Args:
            base_url: Base URL for the AI agent API
            bear_token: Bear token for authentication
            max_retries: Maximum number of retry attempts
        """
        self.base_url = base_url.rstrip("/")
        self.bear_token = bear_token
        self.max_retries = max_retries
        self.headers = {
            "Authorization": f"Bearer {self.bear_token}",
            "Content-Type": "application/json",
            "Accept": "text/event-stream",
        }

    def make_streaming_request(self, prompt: str) -> Iterator[str]:
        """
        Make a streaming request to the AI agent.

        Args:
            prompt: The prompt to send to the AI agent

        Yields:
            Streaming response chunks
        """
        endpoint = f"{self.base_url}"
        payload = {
            "chatId": "7a13070c-bdaf-4322-b3fd-fcd85a351aa6",
            "userId": "681d673fa325b96f8b9017df",
            "thinking": True,
            "deepresearch": False,
            "version": 1,
            "parentMessageId": None,
            "message": {
                "id": f"benny-{int(time.time())}",
                "content": prompt,
                "role": "user",
            },
            "userTimezone": "Asia/Shanghai",
        }

        for attempt in range(self.max_retries + 1):
            try:
                print(
                    f"🚀 Making request (attempt {attempt + 1}/{self.max_retries + 1})..."
                )

                response = requests.post(
                    endpoint,
                    headers=self.headers,
                    json=payload,
                    stream=True,
                    timeout=300,  # 5 minute timeout
                )

                if response.status_code == 200:
                    print("✅ Connection established, streaming response...")
                    yield from self._process_stream(response)
                    return
                else:
                    error_msg = f"HTTP {response.status_code}: {response.text}"
                    print(f"❌ Request failed: {error_msg}")

                    if attempt < self.max_retries:
                        wait_time = 2**attempt  # Exponential backoff
                        print(f"⏳ Retrying in {wait_time} seconds...")
                        time.sleep(wait_time)
                    else:
                        raise Exception(
                            f"All {self.max_retries + 1} attempts failed. Last error: {error_msg}"
                        )

            except requests.exceptions.RequestException as e:
                error_msg = f"Network error: {str(e)}"
                print(f"❌ {error_msg}")

                if attempt < self.max_retries:
                    wait_time = 2**attempt
                    print(f"⏳ Retrying in {wait_time} seconds...")
                    time.sleep(wait_time)
                else:
                    raise Exception(
                        f"All {self.max_retries + 1} attempts failed. Last error: {error_msg}"
                    )

    def _process_stream(self, response: requests.Response) -> Iterator[str]:
        """
        Process streaming response from the AI agent using SSE format.

        Args:
            response: The streaming response object

        Yields:
            Processed response chunks
        """
        full_content = ""

        try:

            def _extract_text_from_payload(payload: Any) -> str:
                if payload is None:
                    return ""

                parsed: Any = payload

                if isinstance(payload, str):
                    payload_str = payload.strip()
                    if not payload_str:
                        return ""

                    # Attempt to parse JSON payloads (e.g. quoted strings, arrays)
                    try:
                        parsed = json.loads(payload_str)
                    except json.JSONDecodeError:
                        parsed = payload_str

                def _flatten(value: Any) -> str:
                    if isinstance(value, str):
                        return value
                    if isinstance(value, (list, tuple)):
                        return "".join(
                            _flatten(item) for item in value if item is not None
                        )
                    if isinstance(value, dict):
                        # Prioritize common content keys
                        for key in ["content", "text", "message", "value", "data"]:
                            if key in value:
                                flattened = _flatten(value[key])
                                if flattened:
                                    return flattened
                        # Fallback: join values to avoid losing information
                        return "".join(_flatten(item) for item in value.values())
                    return str(value)

                text = _flatten(parsed)
                return text

            buffered_chunks: List[str] = []

            def flush_buffer() -> Optional[str]:
                nonlocal buffered_chunks, full_content
                if not buffered_chunks:
                    return None
                combined = "".join(buffered_chunks)
                buffered_chunks = []
                full_content += combined
                return combined

            for decoded_line in response.iter_lines(decode_unicode=True):
                if decoded_line is None:
                    continue
                decoded_line = decoded_line.rstrip("\r")
                if not decoded_line:
                    continue

                # Handle SSE format properly
                if decoded_line.startswith("data: "):
                    flushed = flush_buffer()
                    if flushed:
                        yield flushed

                    data_str = decoded_line[6:]  # Remove 'data: ' prefix

                    # Check for end of stream
                    if data_str.strip() == "[DONE]":
                        break

                    try:
                        # Parse JSON data from SSE
                        data = json.loads(data_str)

                        # Extract content from different possible structures
                        content = ""
                        if "content" in data:
                            content = data["content"]
                        elif "message" in data and "content" in data["message"]:
                            content = data["message"]["content"]
                        elif "text" in data:
                            content = data["text"]
                        elif "choices" in data and len(data["choices"]) > 0:
                            choice = data["choices"][0]
                            if "delta" in choice and "content" in choice["delta"]:
                                content = choice["delta"]["content"]
                            elif "text" in choice:
                                content = choice["text"]

                        if content:
                            flushed = flush_buffer()
                            if flushed:
                                yield flushed

                            full_content += content
                            yield content

                    except json.JSONDecodeError:
                        # Handle malformed JSON as plain text
                        if data_str.strip():
                            flushed = flush_buffer()
                            if flushed:
                                yield flushed

                            full_content += data_str
                            yield data_str

                elif re.match(r"^\d+\s*:", decoded_line):
                    # Handle numeric-prefixed chunks (e.g. "0: ...")
                    _, chunk = decoded_line.split(":", 1)
                    chunk_text = _extract_text_from_payload(chunk)
                    if chunk_text:
                        buffered_chunks.append(chunk_text)

                elif re.match(r"^[a-zA-Z]+\s*:", decoded_line):
                    # Handle other prefixed metadata (e.g. e:, f:, event:)
                    prefix, remainder = decoded_line.split(":", 1)
                    prefix = prefix.strip().lower()
                    remainder = remainder.strip()

                    if not remainder:
                        continue

                    if prefix in {"event", "id"}:
                        continue

                    if prefix in {"e", "f"}:
                        flushed = flush_buffer()
                        if flushed:
                            yield flushed
                        continue

                elif decoded_line.startswith("event: "):
                    flushed = flush_buffer()
                    if flushed:
                        yield flushed
                    # Handle SSE event type (can ignore for content extraction)
                    continue
                elif decoded_line.startswith("id: "):
                    flushed = flush_buffer()
                    if flushed:
                        yield flushed
                    # Handle SSE event ID (can ignore for content extraction)
                    continue
                elif decoded_line.strip() == "":
                    flushed = flush_buffer()
                    if flushed:
                        yield flushed
                    # Empty line indicates end of SSE event
                    continue
                else:
                    flushed = flush_buffer()
                    if flushed:
                        yield flushed
                    # Handle any other format as plain text
                    if decoded_line.strip():
                        full_content += decoded_line + "\n"
                        yield decoded_line + "\n"

            flushed = flush_buffer()
            if flushed:
                yield flushed

        except requests.exceptions.ChunkedEncodingError as e:
            print(f"⚠️ Streaming interrupted: {e}")
            # If we have some content, don't raise an error
            if full_content:
                print("📝 Using partial content received before interruption")
                return
            else:
                raise
        except Exception as e:
            print(f"❌ Error processing stream: {e}")
            # If we have some content, don't raise an error
            if full_content:
                print("📝 Using partial content received before error")
                return
            else:
                raise

    def save_report(self, content: str, reports_dir: Path) -> Path:
        """
        Save the AI agent response to a dated report file.

        Args:
            content: The full response content to save
            reports_dir: Directory to save the report in

        Returns:
            Path to the saved report file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_filename = f"ai_agent_report_{timestamp}.md"
        report_path = reports_dir / report_filename

        # Create report header
        header = f"""# AI Agent Report

**Generated:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Source:** AI Agent

---

"""

        full_report = header + content

        try:
            report_path.write_text(full_report, encoding="utf-8")
            print(f"✅ Report saved to: {report_path}")
            return report_path
        except Exception as e:
            print(f"❌ Failed to save report: {e}")
            raise


def main():
    """Main function for standalone usage."""
    if len(sys.argv) < 4:
        print("Usage: python3 ai_agent_client.py <base_url> <bear_token> <prompt>")
        print(
            "Example: python3 ai_agent_client.py https://api.ai-agent.com your-token 'Create a trading strategy'"
        )
        sys.exit(1)

    base_url = sys.argv[1]
    bear_token = sys.argv[2]
    prompt = sys.argv[3]

    # Initialize client
    client = AIAgentClient(base_url, bear_token)

    try:
        # Create reports directory if it doesn't exist
        reports_dir = Path("reports")
        reports_dir.mkdir(exist_ok=True)

        print(
            f"🤖 Sending prompt to AI agent: {prompt[:100]}{'...' if len(prompt) > 100 else ''}"
        )

        # Make streaming request and collect response
        full_response = ""
        print("\n📡 Streaming response:")
        print("-" * 50)

        for chunk in client.make_streaming_request(prompt):
            print(chunk, end="", flush=True)
            full_response += chunk

        print("\n" + "-" * 50)
        print("✅ Streaming completed")

        # Save report
        report_path = client.save_report(full_response, reports_dir)
        print(f"\n📄 Report saved: {report_path}")

    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
