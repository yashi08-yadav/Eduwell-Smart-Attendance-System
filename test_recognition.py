import face_recognition

# 1. Load the known image (image01.jpeg) and get its face encoding
known_image = face_recognition.load_image_file("images/image01.jpeg")
known_face_encoding = face_recognition.face_encodings(known_image)[0]

print("Encoding for the known image (image01.jpeg) is complete.")

# 2. Now, compare it with the other images
print("====================================")

# Test 1: Compare with the second image of the same person (image02.jpeg)
unknown_image_1 = face_recognition.load_image_file("images/image02.jpeg")
unknown_face_encodings_1 = face_recognition.face_encodings(unknown_image_1)

if len(unknown_face_encodings_1) > 0:
    # Compare the face with the known face
    results = face_recognition.compare_faces([known_face_encoding], unknown_face_encodings_1[0])
    if results[0] == True:
        print("Test 1 (image02.jpeg): Success! This is a picture of you.")
    else:
        print("Test 1 (image02.jpeg): Failure! This is not a picture of you.")
else:
    print("Test 1 (image02.jpeg): No face was found in this picture.")


print("====================================")

# Test 2: Compare with the picture of someone else (other01.jpeg)
unknown_image_2 = face_recognition.load_image_file("images/other01.jpeg")
unknown_face_encodings_2 = face_recognition.face_encodings(unknown_image_2)

if len(unknown_face_encodings_2) > 0:
    # Compare the face with the known face
    results = face_recognition.compare_faces([known_face_encoding], unknown_face_encodings_2[0])
    if results[0] == True:
        print("Test 2 (other01.jpeg): Success! This is a picture of you.")
    else:
        print("Test 2 (other01.jpeg): Failure! This is not a picture of you.")
else:
    print("Test 2 (other01.jpeg): No face was found in this picture.")