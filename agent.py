import asyncio
import logging
import time

from dotenv import load_dotenv
from livekit.agents import AutoSubscribe, JobContext, JobProcess, WorkerOptions, cli, llm
from livekit.agents.pipeline import VoicePipelineAgent
from livekit.plugins import openai, silero

# Load environment variables (LIVEKIT_URL, LIVEKIT_API_KEY, LIVEKIT_API_SECRET, OPENAI_API_KEY)
load_dotenv()

# Setup structured logging
logger = logging.getLogger("voice-agent")


def prewarm(proc: JobProcess):
    """
    Preload necessary models to reduce startup latency.
    """
    proc.userdata["vad"] = silero.VAD.load()


async def entrypoint(ctx: JobContext):
    """
    Main entry point for the agent. Gets called when a job is assigned.
    """
    # 1. Connect to the LiveKit room, only subscribing to audio to save bandwidth
    await ctx.connect(auto_subscribe=AutoSubscribe.AUDIO_ONLY)

    # 2. Instruct the LLM to behave exactly as requested: 
    # Respond with "You said: <text>" and nothing else.
    initial_ctx = llm.ChatContext().append(
        role="system",
        text=(
            "You are a strict repetition bot designed for real-time voice latency testing. "
            "Whenever the user says something, you MUST reply with exactly: 'You said: ' followed by their exact words. "
            "Do not add any other commentary, formatting, or text. Do not answer questions. Just repeat."
        ),
    )

    # 3. Create the VoicePipelineAgent (handles VAD, STT, LLM, TTS, and Interruptions natively)
    agent = VoicePipelineAgent(
        vad=ctx.proc.userdata["vad"],
        stt=openai.STT(),
        llm=openai.LLM(),
        tts=openai.TTS(),
        chat_ctx=initial_ctx,
    )

    # Start the agent in the room
    agent.start(ctx.room, ctx.participant)
    
    # Send a greeting
    await agent.say("Hello! I am an echo bot. I will repeat whatever you say.", allow_interruptions=True)

    # --- Silence Handling ---
    # Monitor the time since the last active user speech. 
    # When > 20 seconds, we will trigger a reminder.
    last_user_speech_time = time.time()

    @agent.on("user_started_speaking")
    def on_user_started_speaking():
        nonlocal last_user_speech_time
        last_user_speech_time = time.time()
        logger.info("Interruption detected: User started speaking.")

    @agent.on("user_stopped_speaking")
    def on_user_stopped_speaking():
        nonlocal last_user_speech_time
        last_user_speech_time = time.time()

    async def silence_monitor():
        nonlocal last_user_speech_time
        # Wait a few seconds initially to let the agent finish its greeting before tracking rigorously.
        await asyncio.sleep(5)
        
        while True:
            await asyncio.sleep(1)
            # If the timestamp diff exceeds 20 seconds, send a reminder
            if time.time() - last_user_speech_time > 20:
                logger.info("20-second silence reached. Playing reminder and resetting timeout.")
                # Reset the timer
                last_user_speech_time = time.time()
                # Play the reminder without interfering with the pipeline state. allow_interruptions=True enforces No Overlap.
                asyncio.create_task(
                    agent.say(
                        "Are you still there? You can say anything and I will repeat it.", 
                        allow_interruptions=True
                    )
                )

    # Start the silence monitoring loop attached to this job
    asyncio.create_task(silence_monitor())


if __name__ == "__main__":
    # Initialize the CLI app using LiveKit's worker runner
    cli.run_app(
        WorkerOptions(
            entrypoint_fnc=entrypoint,
            prewarm_fnc=prewarm,
        )
    )
