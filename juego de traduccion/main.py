import asyncio
import inspect
import random
import re
import scipy.io.wavfile as wav
import sounddevice as sd
import speech_recognition as sr
from googletrans import Translator

DURATION = 4
RATE = 44100
FILE = "output.wav"

words_by_level = {
    "facil": ["gato", "perro", "manzana", "leche", "sol"],
    "medio": ["banano", "escuela", "amigo", "ventana", "amarillo"],
    "dificil": ["tecnologia", "universidad", "informacion", "pronunciacion", "imaginacion"],
}

LEVELS = {
    "facil": (3, 100, "Fácil 🌱"),
    "medio": (3, 150, "Medio ⚡"),
    "dificil": (2, 220, "Difícil 🔥"),
}

clean = lambda s: re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s'-]", "", s.lower().strip()))


async def translate_en(translator, word):
    res = translator.translate(word, src="es", dest="en")
    return clean((await res).text if inspect.isawaitable(res) else res.text)


def record_and_listen(rec):
    print(f"🎙️  Habla ahora ({DURATION}s)...")
    audio_np = sd.rec(int(DURATION * RATE), samplerate=RATE, channels=1, dtype="int16")
    sd.wait()
    wav.write(FILE, RATE, audio_np)
    with sr.AudioFile(FILE) as src:
        audio = rec.record(src)
    try:
        return True, rec.recognize_google(audio, language="en-US")
    except sr.UnknownValueError:
        return False, "No se entendió el audio."
    except sr.RequestError as e:
        return False, f"Error: {e}"


async def main():
    rec = sr.Recognizer()
    translator = Translator()

    while True:
        print("\n🎯 ESPAÑOL ➡️  INGLÉS | Dificultades: facil, medio, dificil")
        lvl = input("Elige dificultad: ").strip().lower()
        if lvl not in words_by_level:
            print("❌ Dificultad inválida.")
            continue

        lives, base_pts, label = LEVELS[lvl]
        max_lives, score, streak, hits = lives, 0, 0, 0
        deck = random.sample(words_by_level[lvl], len(words_by_level[lvl]))

        for i, word in enumerate(deck, 1):
            expected = await translate_en(translator, word)
            print(f"\n--- Ronda {i}/{len(deck)} | ⭐ {score} pts | 🔥 {streak} | {'❤️'*lives}{'🖤'*(max_lives-lives)} ---")
            print(f"🇪🇸 Traduce: >>> {word.upper()} <<<")

            hint = input("[ENTER] grabar o 'p' pista (-30 pts): ").strip().lower() == "p"
            if hint:
                print(f"💡 Empieza con '{expected[0].upper()}' ({len(expected)} letras)")
                input("[ENTER] para grabar...")

            ok, spoken = record_and_listen(rec)
            if not ok:
                streak = 0
                lives -= 1
                print(f"❌ {spoken} | Esperado: '{expected}' | 💔 -1 vida")
                if lives <= 0:
                    break
                continue

            said = clean(spoken)
            hit = said == expected or bool(re.search(rf"\b{re.escape(expected)}\b", said))
            print(f"🗣️  Dijiste: \"{spoken}\" | 🌐 Esperado: \"{expected}\"")

            if hit:
                streak += 1
                pts = max(25, base_pts + (streak - 1) * 25 - (30 if hint else 0))
                score += pts
                hits += 1
                print(f"✅ ¡Correcto! +{pts} pts")
            else:
                streak = 0
                lives -= 1
                print(f"❌ Incorrecto. 💔 -1 vida")
                if lives <= 0:
                    break

        print("\n" + ("🏆 ¡GANASTE!" if lives > 0 else "💀 GAME OVER"))
        print(f"📊 {label} | Puntaje: {score} | Aciertos: {hits}/{len(deck)}")
        if input("¿Jugar otra vez? (s/n): ").strip().lower() not in ("s", "si", "sí", "y"):
            break


if __name__ == "__main__":
    asyncio.run(main())