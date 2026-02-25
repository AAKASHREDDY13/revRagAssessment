# Real-Time Voice Agent (LiveKit)

A real-time voice agent built using LiveKit's Python agents framework. This agent connects to a LiveKit room, uses STT to transcribe user speech, prepends "You said:", and plays back the speech using TTS. It handles speech interruption (No Overlap) effectively using VAD and contains custom background logic to handle silence timeouts.

## Features Core

* **STT → Response → TTS Pipeline**: Captures transcriptions, runs them through an LLM layer with strict instructions to echo, and plays back the exact text.
* **No Overlap (Interruption handling)**: Built on top of `VoicePipelineAgent` and `SileroVAD`. When a user begins speaking (`user_started_speaking` VAD event triggered), any active TTS stream interrupts and cuts off immediately to allow the user to speak. This requires no extra configuration as it leverages the native LiveKit mechanism.
* **Silence Handling**: A background loop monitors `livekit.agents` voice activity events (`user_started_speaking` and `user_stopped_speaking`). If the user remains silent for 20+ seconds, the agent will gracefully inject a reminder into the audio room using `.say(allow_interruptions=True)`.

## Prerequisites

- **[Python 3.9+](https://www.python.org/downloads/)** (The SDK requires Python 3.9 or newer. Python 3.7 will not work!)
- [LiveKit Cloud](https://cloud.livekit.io/) account and project credentials.
- [OpenAI](https://platform.openai.com/) API account for STT (Whisper) and TTS.

## Setup Instructions

1. **Clone the repository**:
   ```bash
   git clone <your-repository-url>
   cd livekit-voice-agent
   ```

2. **Set up a Virtual Environment**:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows use: venv\Scripts\activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables Config**:
   Create a `.env` file in the root of your project:
   ```env
   LIVEKIT_URL=wss://your-project-url.livekit.cloud
   LIVEKIT_API_KEY=your_api_key
   LIVEKIT_API_SECRET=your_api_secret
   OPENAI_API_KEY=your_openai_api_key
   ```

## How to Run

1. Start the agent:
   ```bash
   python agent.py dev
   ```
2. Navigate to [LiveKit Agents Playground](https://agents-playground.livekit.io/) (or a custom frontend).
3. Connect applying your LiveKit credentials.
4. Speak into your microphone.

## SDK Used

- `livekit-agents`: LiveKit's official Python SDK for building intelligent voice and video agents.
- `livekit-plugins-openai`: Integrating STT (Speech-to-Text), LLM, and TTS (Text-to-Speech) using OpenAI native APIs.
- `livekit-plugins-silero`: VAD (Voice Activity Detection) powered by Silero, crucial for handling precise speech interruption.

## Known Limitations

- **Latency**: TTS generation latency from remote APIs.
- **LLM Context**: The Echoing logic heavily relies on system prompt instructions and standard OpenAI latency because the LLM is leveraged to strictly repeat "You said:" to properly orchestrate pipeline execution. Alternatively, writing a mock LLM subclass would remove token execution delays, but this implementation utilizes OpenAI directly for simplicity and seamless conversational state control within LiveKit pipeline.
