
import winsound
import os
import time

sound_file = os.path.abspath("alert.wav")

print("Checking alert sound...")

if os.path.exists(sound_file):

    print("Alert file found!")

    winsound.PlaySound(
        sound_file,
        winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP
    )

    print("Sound is playing. Wait 5 seconds.")

    time.sleep(5)

    winsound.PlaySound(None, winsound.SND_PURGE)

    print("Sound stopped.")

else:

    print("ERROR: alert.wav not found!")
