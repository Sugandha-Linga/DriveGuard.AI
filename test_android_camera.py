
import cv2

# Paste the URL shown in your IP Webcam app
url = "http://192.168.137.89:8080/video"

# Connect to Android camera
cap = cv2.VideoCapture(url)

while True:
    ret, frame = cap.read()

    if not ret:
        print("Cannot receive video. Check the URL.")
        break

    cv2.imshow("Android Camera", frame)

    if cv2.waitKey(1) == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
