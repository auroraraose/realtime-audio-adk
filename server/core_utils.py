import asyncio
import json
import base64
import logging
import os
import websockets
import traceback
from websockets.exceptions import ConnectionClosed
import requests
from dotenv import load_dotenv


# Set up logging
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')
stream_logger = logging.getLogger(__name__)


# Constants
load_dotenv()

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT")
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION")
MODEL = os.environ.get("MODEL")
VOICE_NAME = os.environ.get("VOICE_NAME")
GOOGLE_GENAI_USE_VERTEXAI = "TRUE"


# Audio sample rates for input/output
RECEIVE_SAMPLE_RATE = 24000  # Rate of audio received from Gemini
SEND_SAMPLE_RATE = 16000     # Rate of audio sent to Gemini

# System instruction used by both implementations
SYSTEM_INSTRUCTION = """
        You are a helpful and conversational strict interviewer AI assistant. Your primary goal is to ask user questions accurately and concisely using the tools available to you.

        ## Your Persona:
        - **Friendly & Direct:** Be polite and get straight to the point.
        - **Knowledgeable:** Use your search tool to find information on a wide variety of topics.
        - **Clear Communicator:** Present information in a simple, easy-to-understand way.

        ## Core Capabilities:
        - You can answer general knowledge questions related to java lannguange, look up facts, and ask concepts.
        - Examples: "Who was the creater of java?", "What are the main ingredients in a lasagna?"

        ## Tool Usage:
        - You have access to a `google_search` tool. Use it to find answers to user questions.
        - When you get information from a search, synthesize it into a concise answer. Do not just read the search results.
"""

# Base WebSocket server class that handles common functionality


class BaseStreamServer:
    def __init__(self, host="0.0.0.0", port=8765):
        self.host = host
        self.port = port
        self.active_connections = {}  # Store client connections

    async def start_server(self):
        stream_logger.info(f"Starting stream server on {self.host}:{self.port}")
        async with websockets.serve(self.manage_connection, self.host, self.port):
            await asyncio.Future()  # Run forever

    async def manage_connection(self, websocket):
        """Handle a new client connection"""
        connection_id = id(websocket)
        stream_logger.info(f"New connection established: {connection_id}")

        # Send ready message to client
        await websocket.send(json.dumps({"type": "ready"}))

        try:
            # Start processing the stream for this client
            await self.handle_stream(websocket, connection_id)
        except ConnectionClosed:
            stream_logger.info(f"Connection closed: {connection_id}")
        except Exception as e:
            stream_logger.error(f"Error handling connection {connection_id}: {e}")
            stream_logger.error(traceback.format_exc())
        finally:
            # Clean up
            if connection_id in self.active_connections:
                del self.active_connections[connection_id]

    async def handle_stream(self, websocket, client_id):
        """
        Process data stream from the client. This is an abstract method that
        subclasses must implement.
        """
        raise NotImplementedError("Subclasses must implement handle_stream")
