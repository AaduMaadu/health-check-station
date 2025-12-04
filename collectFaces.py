#from picamera2 import Picamera2
import time
import cv2
import os
import numpy as np
from PIL import Image
import json

USER_FILE = "saved_model/users.json"

def load_users():
    if os.path.exists(USER_FILE):
        with open(USER_FILE, "r") as f:
            return json.load(f)
    return {}
    
def save_users(user_dict):
    with open(USER_FILE, "w") as f:
        json.dump(user_dict, f)

def collectFaces():
    user_dict = load_users()
    camera = cv2.VideoCapture(0)
    time.sleep(0.1)
    face_detector = cv2.CascadeClassifier('haarcascade_frontalface_default.xml')
    dir = os.path.dirname("training_data/")
    if not os.path.exists(dir):
        os.makedirs(dir)
    
    promptId = input("Input user ID: ")
    user_id = int(promptId)
    
    #Ask for name if Id not already in dict
    if str(user_id) not in user_dict:
        name = input("Enter user name: ")
        user_dict[str(user_id)] = name
        save_users(user_dict)
        print(f"Added new user: {user_id} -> {name}")
    else:
        print(f"User {user_id} exists already as {user_dict[str(user_id)]}")
        
    count = 1
    latestDir = "training_data/Person." + str(user_id) + '.' + str(count) + ".jpg"
    while(os.path.exists(latestDir)):
        count += 1
        latestDir = "training_data/Person." + str(user_id) + '.' + str(count) + ".jpg"
    count -= 1
    
    while(True):
        ret, image = camera.read()
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    
        faces = face_detector.detectMultiScale(gray, 1.1, 5)
        for (x,y,w,h) in faces:
            cv2.rectangle(image, (x,y), (x+w,y+h), (255,0,0), 2)
            count += 1
            imgDir = "training_data/Person." + str(user_id) + '.' + str(count) + ".jpg"
            while(os.path.exists(imgDir)):
                count += 1
                imgDir = "training_data/Person." + str(user_id) + '.' + str(count) + ".jpg"
            cv2.imwrite(imgDir, gray[y:y+h,x:x+w])
    
        cv2.imshow('frame', image)
    
        # press 'q' for at least 100ms to stop this capturing process
        if cv2.waitKey(100) & 0xFF == ord('q'):
            break
    
        # We are taking 100 images for each person for the training data
        # If image taken reach 100, stop taking video
        elif count>100:
            break
    
    camera.release()
    cv2.destroyAllWindows()
        
    print("Class id " + str(user_id) + " now has " + str(count) + " images")
# End collectFaces


def trainModel():
    recognizer = cv2.face.LBPHFaceRecognizer_create()

    detector = cv2.CascadeClassifier("haarcascade_frontalface_default.xml");

    # Get all file paths
    imagePaths = [os.path.join('training_data',f) for f in os.listdir('training_data')] 

    faceSamples=[]
    ids = []

    # Loop through all the file path
    for imagePath in imagePaths:
        PIL_img = Image.open(imagePath).convert('L')

        img_numpy = np.array(PIL_img,'uint8')
        id = int(os.path.split(imagePath)[-1].split(".")[1])

        # Getting the face from the training images
        faces = detector.detectMultiScale(img_numpy)

        # Looping for each face and appending it to their respective IDs
        for (x,y,w,h) in faces:
            faceSamples.append(img_numpy[y:y+h,x:x+w])
            ids.append(id)

    # Training the model using the faces and IDs
    recognizer.train(faceSamples, np.array(ids))

    dir = os.path.dirname("saved_model/")
    if not os.path.exists(dir):
        os.makedirs(dir)

    recognizer.write('saved_model/s_model.yml')
# End trainModel


def classify(bUseTimeout):
    user_dict = load_users()
    
    recognizer = cv2.face.LBPHFaceRecognizer_create()

    dir = os.path.dirname("saved_model/")
    if not os.path.exists(dir):
        os.makedirs(dir)

    recognizer.read('saved_model/s_model.yml')

    faceCascade = cv2.CascadeClassifier('haarcascade_frontalface_default.xml');

    # font style
    font = cv2.FONT_HERSHEY_SIMPLEX

    camera = cv2.VideoCapture(0)

    Id_raw = 0
    timeout = 30

    while True:
        time.sleep(0.01)
        ret, image = camera.read()
        
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        faces = faceCascade.detectMultiScale(gray, 1.1, 5)
        for(x,y,w,h) in faces:
            cv2.rectangle(image, (x-20,y-20), (x+w+20,y+h+20), (0,255,0), 4)

            # Recognize the face belongs to which ID
            Id_raw, confidence = recognizer.predict(gray[y:y+h,x:x+w])

            # Format label
            Id = "User " + str(Id_raw) + ": " + str(user_dict.get(str(Id_raw), "Unknown"))
            label = Id + f" {(100-confidence)/100.0:.2f}"

            # Set rectangle around face and name of the person
            cv2.rectangle(image, (x-22,y-90), (x+w+22, y-22), (0,255,0), -1)
            cv2.putText(image, str(label), (x,y-40), font, 0.80, (0,0,0), 3)

        # Display the video frame with the bounded rectangle
        cv2.imshow('frame',image) 

        # press q to close the program
        if cv2.waitKey(100) & 0xFF == ord('q'):
            break
        if timeout <= 0 and bUseTimeout:
            break

        # timeout after 500
        timeout = timeout - 1
        if (timeout % 5 == 0) and bUseTimeout:
            print(timeout)

    
    camera.release()

    # Close all windows
    cv2.destroyAllWindows()

    print(Id_raw)
    return Id_raw
# End classify
