import os
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import whisper
from pydub import AudioSegment

# Enable logging
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# Load the Whisper model (using 'base' or 'tiny' for Render's memory limits)
print("Loading Whisper model...")
model = whisper.load_model("tiny") 

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Hi! Send or forward me any video, and I will transcribe the audio into text for you!")

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Determine if it's a video file or an inline video note
    video = update.message.video or update.message.video_note
    
    if not video:
        await update.message.reply_text("Please send a valid video file.")
        return

    status_message = await update.message.reply_text("Downloading your video... Please wait.")
    
    # 1. Download the video file
    video_file = await context.bot.get_file(video.file_id)
    video_path = "input_video.mp4"
    await video_file.download_to_drive(video_path)
    
    await status_message.edit_text("Processing audio and transcribing...")

    try:
        # 2. Extract and transcribe audio using Whisper
        # Whisper can actually read video files directly if ffmpeg is installed!
        result = model.transcribe(video_path)
        transcript = result.get("text", "").strip()

        # 3. Send the result back
        if transcript:
            # If text is too long for one message (limit is 4096 characters)
            if len(transcript) > 4000:
                for i in range(0, len(transcript), 4000):
                    await update.message.reply_text(transcript[i:i+4000])
            else:
                await update.message.reply_text(f"**Transcription:**\n\n{transcript}")
        else:
            await update.message.reply_text("Could not detect any speech in this video.")

    except Exception as e:
        logging.error(f"Error during transcription: {e}")
        await update.message.reply_text("Sorry, an error occurred while processing your video.")
    
    finally:
        # Clean up files to save disk space on Render
        if os.path.exists(video_path):
            os.remove(video_path)
        await status_message.delete()

def main():
    # Get token from environment variables (configured on Render)
    TOKEN = os.environ.get("TELEGRAM_TOKEN")
    
    if not TOKEN:
        print("Error: TELEGRAM_TOKEN environment variable not set.")
        return

    application = Application.builder().token(TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.VIDEO | filters.VIDEO_NOTE, handle_video))

    print("Bot is polling...")
    application.run_polling()

if __name__ == '__main__':
    main()
