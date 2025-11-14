from flask import Flask, render_template, request, jsonify, redirect, url_for, session
import csv
from datetime import datetime, timedelta
from chatbot import get_intent_and_entities
from flask_cors import CORS
import json

app = Flask(__name__)
CORS(app)

# Set a secret key for session management
app.secret_key = 'your_secret_key_here'  # Replace with a secure key

# Route for the home page
@app.route('/')
def index():
    """Render the initial page with Ernakulam as source."""
    if 'logged_in' not in session:
        return redirect(url_for('login'))  # Redirect to login if not logged in
    return render_template('index.html', districts=districts)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Render the login page and handle login submissions."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Simple hardcoded username and password check (for demonstration)
        if username == 'admin' and password == '1234':  # Change these to your desired credentials
            session['logged_in'] = True  # Set session variable
            return redirect(url_for('index'))  # Redirect to home page
        else:
            return render_template('login.html', error="Invalid username or password.")
    
    return render_template('login.html')  # Render login page for GET requests

# Load itineraries data
with open("itineraries.json") as f:
    itineraries = json.load(f)

@app.route("/chatbot", methods=["POST"])
def chatbot():
    user_input = request.json.get("message")
    intent, entities = get_intent_and_entities(user_input)
    
    if intent == "itinerary_request" and entities["location"] and entities["duration"]:
        location = entities["location"].lower()
        duration = entities["duration"]
        
        if location in itineraries and duration in itineraries[location]:
                response = f"{duration.capitalize()} itinerary for {location.capitalize()}:\n" + "\n".join(itineraries[location][duration])
        else:
            response = "I’m sorry, I don’t have an itinerary for that request."
    elif intent == "places_to_visit" and entities["location"]:
        location = entities["location"].lower()
        if location in itineraries:
            response = f"Popular places to visit in {location.capitalize()}: " + ", ".join(itineraries[location].keys())
        else:
            response = "I’m sorry, I don’t have information on that location."
    else:
        response = "I'm not sure how to help with that. Could you clarify your request?"

    return jsonify({"response": response})

# Load transport data
def load_transport_data():
    transport_data = []
    try:
        with open('transport_data.csv', mode='r') as file:
            reader = csv.DictReader(file)
            for row in reader:
                transport_data.append({
                    'Start District': row['Start District'],
                    'End District': row['End District'],
                    'Mode': row['Mode'],
                    'Transport Name': row['Transport Name'],
                    'Dept Hour': int(row['Dept Hour']),
                    'Dept Minute': int(row['Dept Minute']),
                    'Arr Hour': int(row['Arr Hour']),
                    'Arr Minute': int(row['Arr Minute']),
                    'Duration (min)': int(row['Duration (min)']),
                    'Distance (km)': int(row['Distance (km)']),
                    'Base Fare': float(row['Base Fare'])
                })
    except FileNotFoundError:
        print("Error: The 'transport_data.csv' file was not found.")
    return transport_data

# Load distance matrix data to get all districts
def load_distance_matrix():
    districts = []
    try:
        with open('distance_matrix.csv', mode='r') as file:
            reader = csv.DictReader(file)
            for row in reader:
                districts.append(row['district'])
    except FileNotFoundError:
        print("Error: The 'distance_matrix.csv' file was not found.")
    return districts

# Load data into memory
transport_data = load_transport_data()
districts = load_distance_matrix()



# Fare calculation logic
def calculate_fare(transport):
    fare = int(transport['Base Fare'])
    
    # Add additional charges based on transport mode
    if transport['Mode'] == 'Cab':
        if '7-seater' in transport['Transport Name']:
            fare *= 1.2  # 20% more for 7-seater
        fare += transport['Distance (km)'] * 12  # ₹12 per km
    
    elif transport['Mode'] == 'Train':
        if 'AC' in transport['Transport Name']:
            fare += 300  # Additional ₹80 for AC class
        else:
            fare += 20  # ₹20 for General class
    
    elif transport['Mode'] == 'Flight':
        if 'Business Class' in transport['Transport Name']:
            fare *= 1.5  # 50% more for business class
        else:
            fare = 4000  # Minimum price for economy class
    
    elif transport['Mode'] == 'Bus':
        fare += transport['Distance (km)'] * 1.5  # ₹1.5 per km
    
    return fare

# Function to load accommodation data from CSV
def load_accommodation_data(destination):
    accommodations = []
    with open('accommodation_data.csv', newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            if row['District'] == destination:  # Filter by destination
                accommodations.append(row)
    return accommodations


def index():
    return render_template('index.html', districts=districts)

@app.route('/preview', methods=['POST'])
def preview():

    transport_details = {
        'source': request.form['source'],
        'destination': request.form['destination'],
        'user_time': request.form['time'],
        'user_date': request.form['date'],
    }

    source = request.form['source']
    destination = request.form['destination']
    user_time = request.form['time']
    user_date = request.form['date']

    user_datetime = datetime.strptime(f"{user_date} {user_time}", "%Y-%m-%d %H:%M")

    filtered_transport = [entry for entry in transport_data if entry['Start District'] == source and entry['End District'] == destination]
    
    next_day = user_datetime + timedelta(days=1)
    filtered_transport = [entry for entry in filtered_transport if user_datetime <= datetime(user_datetime.year, user_datetime.month, user_datetime.day, entry['Dept Hour'], entry['Dept Minute']) <= next_day]
    
    filtered_transport.sort(key=lambda x: (x['Dept Hour'], x['Dept Minute']))
    
    for transport in filtered_transport:
        transport['Calculated Fare'] = calculate_fare(transport)

    transport_by_mode = {}
    for entry in filtered_transport:
        mode = entry['Mode']
        if mode not in transport_by_mode:
            transport_by_mode[mode] = []
        transport_by_mode[mode].append(entry)

    # Only include the first two results for each mode
    preview_transport_by_mode = {mode: transports[:2] for mode, transports in transport_by_mode.items()}
    
    accommodations = load_accommodation_data(destination)

    return render_template('preview.html', transport_by_mode=preview_transport_by_mode,accommodations=accommodations, info=transport_details)


# Route to get transport options based on source, destination, time, and date
@app.route('/get_transport_options', methods=['POST'])
def get_transport_options():
    source = request.form['source']
    destination = request.form['destination']
    user_time = request.form['time']
    user_date = request.form['date']
    
    # Combine date and time to form a datetime object
    user_datetime = datetime.strptime(f"{user_date} {user_time}", "%Y-%m-%d %H:%M")
    
    # Filter transport data based on the selected source and destination
    filtered_transport = [entry for entry in transport_data if entry['Start District'] == source and entry['End District'] == destination]
    
    # Filter based on time (from the user input time to 24 hours next day)
    next_day = user_datetime + timedelta(days=1)
    filtered_transport = [entry for entry in filtered_transport if user_datetime <= datetime(user_datetime.year, user_datetime.month, user_datetime.day, entry['Dept Hour'], entry['Dept Minute']) <= next_day]
    
    # Sort by time (default order)
    filtered_transport.sort(key=lambda x: (x['Dept Hour'], x['Dept Minute']))
    
    # Adjust fare for each transport option based on its type (Cab, Train, Flight, Bus)
    for transport in filtered_transport:
        transport['Calculated Fare'] = (calculate_fare(transport))

    # Group transport by mode
    transport_by_mode = {}
    for entry in filtered_transport:
        mode = entry['Mode']
        if mode not in transport_by_mode:
            transport_by_mode[mode] = []
        transport_by_mode[mode].append(entry)
    
    # Provide the filtered results back to the user
    return render_template('results.html', transport_by_mode=transport_by_mode)

# Route for viewing detailed transport option
@app.route('/details', methods=['POST'])
def details():
    # Retrieve and convert transport details from form data
    transport_details = {
        "Start District": request.form.get('start_district', 'N/A'),
        "End District": request.form.get('end_district', 'N/A'),
        "Mode": request.form.get('mode', 'N/A'),
        "Transport Name": request.form.get('transport_name', 'N/A'),
        "Dept Hour": int(request.form.get('dept_hour', 0)),
        "Dept Minute": int(request.form.get('dept_minute', 0)),
        "Arr Hour": int(request.form.get('arr_hour', 0)),
        "Arr Minute": int(request.form.get('arr_minute', 0)),
        "Duration (min)": int(request.form.get('duration', 0)),
        "Distance (km)": float(request.form.get('distance', 0)),
        "Base Fare": float(request.form.get('base_fare', 0))
    }

    # Calculate the fare
    transport_details['Calculated Fare'] = calculate_fare(transport_details)
    
    # Render the details page with transport data
    return render_template('details.html', transport=transport_details)

# Ensure the app is running only when executed directly
if __name__ == '__main__':
    app.run(debug=True)
