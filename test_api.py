import requests

# The URL of your running server's API endpoint
url = "http://127.0.0.1:5000/recognize"

# The path to the image we want to test (this one should match)
image_path = "images/image02.jpeg"

print(f"Sending {image_path} to the server for recognition...")

try:
    # Open the image file in binary-read mode
    with open(image_path, 'rb') as image_file:
        # Prepare the file for the request
        files = {'image': image_file}
        
        # Send the POST request to the server
        response = requests.post(url, files=files)
        
        # Print the server's response
        print("Server response:")
        print(response.json())

except FileNotFoundError:
    print(f"Error: The test image '{image_path}' was not found.")
except requests.exceptions.ConnectionError:
    print("Error: Could not connect to the server. Is app.py still running?")