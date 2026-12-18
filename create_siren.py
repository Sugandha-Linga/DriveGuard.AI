

import math
import wave
import struct

# Alert sound settings
sample_rate = 22050
duration = 25
volume = 0.9

# Create a new emergency beep-beep sound
with wave.open("alert.wav", "w") as audio:

    audio.setnchannels(1)
    audio.setsampwidth(2)
    audio.setframerate(sample_rate)

    frames = []

    for i in range(sample_rate * duration):

        t = i / sample_rate
        cycle = t % 1.2

        # Two short emergency beeps followed by a pause
        if cycle < 0.25 or (0.4 <= cycle < 0.65):
            frequency = 1000
            sample = volume * math.sin(2 * math.pi * frequency * t)
        else:
            sample = 0

        frames.append(
            struct.pack("<h", int(sample * 32767))
        )

    audio.writeframes(b"".join(frames))

print("Emergency alert sound created successfully!")
print("File name: alert.wav")
print("Duration: 25 seconds")
