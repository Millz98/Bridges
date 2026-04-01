import requests
import base64
import json

url = 'http://127.0.0.1:8080'
headers = {'Content-Type': 'application/json'}

def create_and_send_container():
    # Collect information from the user
    sender_user_id = input("Enter sender user ID: ")
    receiver_user_id = input("Enter receiver user ID: ")
    payload_path = input("Enter the path to the file you want to send: ")
    cargo_type = input("Enter the cargo type: ")

    # Read the file content
    with open(payload_path, 'rb') as file:
        payload = file.read()

    # Prepare data to send
    data_to_send = {
        'user_id': sender_user_id,
        'recipient_id': receiver_user_id,
        'payload': base64.b64encode(payload).decode('utf-8'),
        'cargo_type': cargo_type
    }

    # Send the container to the receiver
    response = requests.post(f"{url}/send", json=data_to_send, timeout=10)
    encrypted_data = base64.b64decode(response.json()['encrypted_data'].encode('utf-8'))

    # Simulate sending encrypted_data to the receiver (for testing purposes)
    # You might use a network protocol or storage mechanism for actual transmission
    # For testing, you can copy the contents of `encrypted_data` and send it manually to the receiver

if __name__ == "__main__":
    create_and_send_container()
