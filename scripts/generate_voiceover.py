"""Generate natural Kokoro (af_heart) voice-over clips for the Walk-In Body Room & Kid Game."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from pathlib import Path

DEFAULT_KOKORO_URL = "http://localhost:8880/v1/audio/speech"
DEFAULT_VOICE = "af_heart"
ONNX_MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
ONNX_VOICES_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


# Natural, calm, kid-friendly 3-act Museum Guide scripts (top-to-bottom).
NARRATION_SCRIPTS: dict[str, dict[str, str]] = {
    "Trachea (Windpipe)": {
        "act1": "Welcome inside the body! Look right ahead at the ringed tube — that is your windpipe, called the trachea.",
        "act2": "See how it splits into two paths? Those branches carry fresh air straight into both of your lungs.",
        "act3": "Sturdy little rings keep your windpipe wide open like a bendy straw every single time you breathe!",
    },
    "Right Lung": {
        "act1": "Now look at this big, soft pink cushion beside you — that is your Right Lung.",
        "act2": "It connects to your windpipe branches and passes fresh oxygen right over to your beating heart.",
        "act3": "Inside are millions of tiny air bubbles that puff up like balloons and give your body energy!",
    },
    "Heart": {
        "act1": "Right in the center of our chest room is the star of the show — your beating Heart!",
        "act2": "Blue veins bring tired blood back in, and the big red arch on top sends fresh blood back out.",
        "act3": "Thump, thump! Your heart is a super-strong muscle that pumps blood from your head all the way to your toes!",
    },
    "Aortic Arch": {
        "act1": "Look up above the heart at that big curved red bridge — that is the Aortic Arch.",
        "act2": "Fresh blood shoots up out of the heart, curves over this arch, and flows down the red river beside your spine.",
        "act3": "Those three branches on top work like express slides sending energy straight to your brain and arms!",
    },
    "Liver": {
        "act1": "Now we are inside the tummy room! On your left is your smooth, wedge-shaped Liver.",
        "act2": "It sits right next to your stomach and intestines, cleaning every single nutrient from your lunch.",
        "act3": "Your liver is a friendly chemistry lab that stores energy so you can run, jump, and play!",
    },
    "Stomach": {
        "act1": "Right beside the liver hangs your pink, J-shaped Stomach!",
        "act2": "Food slides down the esophagus from above, then leaves the stomach into your wiggly small intestine below.",
        "act3": "Your stomach is a stretchy tummy blender that turns crunchy apples and snacks into warm, smooth soup!",
    },
    "Small Intestine": {
        "act1": "Look right in front of you at the wiggly, coiled Small Intestine.",
        "act2": "It connects your stomach above to the wider large intestine framing it all around.",
        "act3": "Millions of tiny soft fingers inside soak up vitamins and energy from your food to help you grow strong!",
    },
    "Right Kidney": {
        "act1": "Let's visit the back wall! Tucked beside your spine is your bean-shaped Kidney.",
        "act2": "Blood comes in from the red river, gets washed clean, returns to the blue river, and extra water goes down the little tubes.",
        "act3": "Your kidneys are like magic water filters that keep your blood squeaky clean all day and all night!",
    },
}

GAME_AND_ACTION_CLIPS: dict[str, str] = {
    "game_mission_0": "Let's play Body Explorer! Can you tap the red beating Heart right in front of you?",
    "game_mission_1": "Awesome! Now can you tap a soft pink Lung that puffs up when you breathe?",
    "game_mission_2": "Yay! Next, let's go to the tummy room. Can you tap the J-shaped Stomach?",
    "game_mission_3": "Super! Now tap the smooth brown Liver sitting right next to the stomach!",
    "game_mission_4": "You are amazing! Tap the wiggly, coiled Small Intestine right below the stomach!",
    "game_mission_5": "Last star! Tap a dark-red bean-shaped Kidney on the back wall!",
    "game_win_0": "Woohoo! You found it! Here comes a shiny gold star!",
    "game_win_1": "Yay! High five! You are a real Body Explorer!",
    "game_win_2": "Awesome job! You nailed it!",
    "game_victory": "Hooray! You collected all six gold stars! You are an official Body Explorer champion!",
    "game_oops_0": "Good try! Look closely at the bright clue and try tapping again!",
    "game_oops_1": "Almost! That's a different helper — try another organ nearby!",
    "action_eat": "Chomp, chomp! Watch the golden apple slide down the throat, splash into the stomach, and wiggle through the intestines!",
    "action_breath": "Breathe in big and deep! Watch both pink lungs puff up with sparkling blue air bubbles!",
    "action_run": "Ready, set, run! Feel your heart pound super fast as red blood cells zoom through the pipes!",
}


def build_clip_scripts() -> dict[str, str]:
    clips: dict[str, str] = dict(GAME_AND_ACTION_CLIPS)
    for name, acts in NARRATION_SCRIPTS.items():
        slug = _slugify(name)
        for act_key, text in acts.items():
            clips[f"{slug}_{act_key}"] = text
    return clips


def _synth_via_http(text: str, out_path: Path, voice: str, url: str) -> bool:
    payload = json.dumps({
        "model": "kokoro",
        "input": text,
        "voice": voice,
        "response_format": "wav",
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            out_path.write_bytes(resp.read())
        return True
    except Exception:
        return False


def _ensure_onnx_models(cache_dir: Path) -> tuple[Path, Path]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    model_path = cache_dir / "kokoro-v1.0.onnx"
    voices_path = cache_dir / "voices-v1.0.bin"
    if not model_path.exists():
        urllib.request.urlretrieve(ONNX_MODEL_URL, model_path)
    if not voices_path.exists():
        urllib.request.urlretrieve(ONNX_VOICES_URL, voices_path)
    return model_path, voices_path


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    audio_dir = repo_root / "output" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    for old_wav in audio_dir.glob("*.wav"):
        old_wav.unlink()

    voice = os.environ.get("KOKORO_VOICE", DEFAULT_VOICE)
    kokoro_url = os.environ.get("KOKORO_BASE_URL", DEFAULT_KOKORO_URL)
    clips = build_clip_scripts()

    first_key, first_text = next(iter(clips.items()))
    use_http = _synth_via_http(first_text, audio_dir / f"{first_key}.wav", voice, kokoro_url)

    kokoro_onnx_engine = None
    sf_mod = None
    if not use_http:
        import soundfile as sf
        from kokoro_onnx import Kokoro

        sf_mod = sf
        model_path, voices_path = _ensure_onnx_models(Path.home() / ".cache" / "kokoro-onnx")
        kokoro_onnx_engine = Kokoro(str(model_path), str(voices_path))

    generated = 1 if use_http else 0
    for key, text in clips.items():
        out_path = audio_dir / f"{key}.wav"
        if use_http:
            if key == first_key:
                continue
            if _synth_via_http(text, out_path, voice, kokoro_url):
                generated += 1
        elif kokoro_onnx_engine is not None and sf_mod is not None:
            samples, sample_rate = kokoro_onnx_engine.create(text, voice=voice, speed=0.98, lang="en-us")
            sf_mod.write(str(out_path), samples, sample_rate)
            generated += 1

    print(f"Generated {generated}/{len(clips)} Kokoro ({voice}) clips in {audio_dir}")


if __name__ == "__main__":
    main()
