# Video RAG





https://github.com/user-attachments/assets/3bd783f3-0e21-4b61-a060-60f47aade9ec




Ask your videos a question and jump straight to the moment that answers it.

Most RAG demos search documents. This one searches footage, and it watches as well as listens. So "when did we discuss the pricing objection?" and "show me when the machine starts shaking" both land on the exact second.

## How it works

Every video gets indexed twice. Whisper turns the audio into timestamped transcript segments, embedded with `text-embedding-3-small`. ffmpeg pulls a frame every three seconds and CLIP embeds each one locally. Both sets of vectors live in Postgres with pgvector, in their own tables.

They stay separate on purpose. CLIP and the text model occupy different vector spaces, so averaging a frame vector with a transcript vector gives you a number that means nothing. A query is embedded twice instead, once per space, and each index is searched on its own terms.

Merging the results is the interesting bit. CLIP text to image scores bunch around 0.2 to 0.35 while text to text scores sit near 0.7 to 0.9, so adding them hands the transcript a win it did not earn. The lists are fused by rank position instead, using reciprocal rank fusion. A question with no visual signal still finds the right line of dialogue, and a question nobody ever said out loud still finds the right frame.

`gpt-4o-mini` writes the answer from the retrieved segments, the best matching frames as images, and the conversation so far, which is what lets "and what happens right after that?" become searchable. Answers cite timestamps, and clicking one seeks the player. Chats are stored in Postgres, so they survive a restart.

## Running it

Needs Docker and uv. ffmpeg ships inside the virtualenv.

```
uv sync
cp .env.example .env      # add your OpenAI key
docker compose up -d
uv run python -m db.migrate
uv run streamlit run app/streamlit_app.py
```

Upload an mp4 from the sidebar, press Process video, wait for indexing, then ask it something. To index without the UI, `uv run python -m videorag.cli ingest path/to/video.mp4`.

## Cost and tuning

Frame embedding runs on your CPU and costs nothing. Whisper is the only real expense at about $0.006 a minute, so ten minutes of video runs you six cents. Chat turns are fractions of a cent.

Settings live in `.env`. `FRAME_INTERVAL_SEC` is the dial worth thinking about, since sampling more often catches brief visual events but multiplies embedding time and stored rows. `VISION_FRAME_COUNT=0` gives text only answers for slightly less money.

## Rough edges

Upload the same file twice and you index it twice. Videos are capped at an hour, because Whisper takes a 25MB upload and audio chunking is not built yet. Anything briefer than the sampling interval can slip past unseen.
