import requests
import base64
import json

url = 'http://127.0.0.1:8080'
headers = {'Content-Type': 'application/json'}

def receive_and_decrypt_container():
    # Simulate receiving encrypted_data (for testing purposes)
    # You might receive this data through a network protocol or storage mechanism in a real scenario
    encrypted_data = b'...'  # Copy the contents from the sender

    # Sample data to receive
    data_to_receive = {
        'user_id': 'receiver_user_id',
        'recipient_id': 'sender_user_id',
        'encrypted_data': base64.b64encode(encrypted_data).decode('utf-8')
    }

    # Receive the container and decrypt
    response = requests.post(f"{url}/receive", json=data_to_receive, timeout=10)
    decrypted_data = response.json()['decrypted_data']

    # Decode the payload (file content in this case)
    payload = base64.b64decode(decrypted_data)

    # Save the payload to a file or process it as needed
    with open('received_file.txt', 'wb') as file:
        file.write(payload)

    print("Received and saved the payload to 'received_file.txt'.")

if __name__ == "__main__":
    receive_and_decrypt_container()
