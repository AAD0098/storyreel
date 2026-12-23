# Background video and music

For a first draft, omit `--bg` and `--music`. Storyreel generates an animated
gradient so you can check the captions before choosing footage.

## Find material you can publish

| Source | What to check before posting |
| --- | --- |
| [Pexels video](https://www.pexels.com/license/) | Look for portrait footage with movement near the centre. Credit is optional under the Pexels licence. Avoid implying that a person or brand in the clip endorses your story. |
| [Incompetech music](https://incompetech.com/music/royalty-free/licenses/) | For the free Creative Commons option, select the track and copy the generated credit into your post. Keep the licence link and note edits such as looping or trimming. |
| [YouTube Audio Library](https://support.google.com/youtube/answer/3376882?hl=en) | For YouTube, check the track's licence when downloading the MP3. Copy any required attribution into the video description. Check permission separately before posting elsewhere. |

Save the asset URL, creator, download date, licence and credit text alongside
your project. If a track is only cleared for use inside a particular app,
leave out `--music` and add it there.

## Record your own gameplay at 1080 × 1920

Check the game's video policy for your intended use, including monetisation.
Hide notifications and private chat before recording.

1. In [OBS Studio](https://obsproject.com/kb/obs-studio-overview), open
   **Settings → Video**. Set both **Base (Canvas) Resolution** and
   **Output (Scaled) Resolution** to `1080x1920` and choose 30 fps.
2. Add a capture source for the game window. Scale it proportionally until
   it fills the canvas. For a landscape game, match the height and drag the
   source left or right to frame the action. The sides will fall outside
   the canvas. Check that essential controls or scores remain visible.
3. Record ten seconds, stop and play the file back. Check for black bars
   and make sure the subject stays visible. Storyreel uses the video's
   picture only, so game audio won't be in the rendered story.

## Preview locally

Save the recording as `play.mkv` and put it beside `story.txt` (title on
the first line, then a blank line and your story). With a local music file
named `music.mp3`, run:

```bash
storyreel make story.txt --tts silent --bg play.mkv --music music.mp3 --size 1080x1920 --seed 42
```

Open the MP4 in `out/`. Check that captions don't cover the action.
`--tts silent` disables narration but leaves the music audible. For the final
mix, select a voice engine and listen again: the music gets quieter during
speech. Adjust `--music-volume` if needed.
