from flask import Flask, send_from_directory
from flask_socketio import SocketIO
from flask_cors import CORS
import serial
import threading
import json
import time

app = Flask(__name__, static_folder='../frontend/static', static_url_path='/static')
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# --- Serial Communication ---
ser = None
SERIAL_PORT = '/dev/ttyACM0'  # Change this to your STM32's serial port
BAUD_RATE = 115200

def init_serial():
    global ser
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=1)
        print(f"Connected to {SERIAL_PORT}")
    except serial.SerialException as e:
        print(f"Error: Could not open serial port {SERIAL_PORT}. {e}")
        ser = None

def serial_reader_thread():
    global ser
    while True:
        if ser and ser.is_open:
            try:
                line = ser.readline().decode('utf-8').strip()
                if line:
                    print(f"STM32: {line}")
                    try:
                        data = json.loads(line)
                        socketio.emit('stm32_data', data)
                    except json.JSONDecodeError:
                        # Handle non-JSON status messages if any
                        socketio.emit('stm32_status', {'message': line})
            except serial.SerialException:
                print("Serial port disconnected. Attempting to reconnect...")
                ser.close()
                ser = None
                while not ser:
                    init_serial()
                    time.sleep(5)
        else:
            time.sleep(1)

# --- Flask Routes ---
@app.route('/')
def index():
    return send_from_directory('../frontend', 'index.html')

# --- SocketIO Events ---
@socketio.on('connect')
def handle_connect():
    print('Client connected')
    # Request initial parameters when a client connects
    send_to_stm('{"command": "get_all"}')

@socketio.on('disconnect')
def handle_disconnect():
    print('Client disconnected')

@socketio.on('update_parameter')
def handle_update_parameter(data):
    """
    data: {"parameter": "param_name", "value": "param_value"}
    """
    print(f"Received update from client: {data}")
    parameter = data.get('parameter')
    value = data.get('value')
    if parameter and value is not None:
        command = {
            "command": "set",
            "parameter": parameter,
            "value": int(value)
        }
        send_to_stm(json.dumps(command))

def send_to_stm(message):
    global ser
    if ser and ser.is_open:
        try:
            ser.write((message + '\\n').encode('utf-8'))
            print(f"Sent to STM32: {message}")
        except serial.SerialException as e:
            print(f"Error writing to serial port: {e}")
    else:
        print("Serial port not connected. Cannot send message.")

if __name__ == '__main__':
    init_serial()
    threading.Thread(target=serial_reader_thread, daemon=True).start()
    socketio.run(app, debug=True, port=5000)
