import random
import csv
from datetime import timedelta, datetime

# Load the distance matrix from CSV
def load_distance_matrix(filename):
    distance_matrix = {}
    with open(filename, mode="r") as file:
        reader = csv.reader(file)
        districts = next(reader)[1:]  # Skip the first column header
        for row in reader:
            start_district = row[0]
            distances = list(map(int, row[1:]))
            for end_district, distance in zip(districts, distances):
                distance_matrix[(start_district, end_district)] = distance
    return distance_matrix

def get_distance(start_district, end_district, distance_matrix):
    return distance_matrix.get((start_district, end_district), None)

# Load the distance matrix
distance_matrix = load_distance_matrix("distance_matrix.csv")

# Define some constants based on project requirements
DISTRICTS = ["Thiruvananthapuram", "Kollam", "Pathanamthitta", "Alappuzha", "Kottayam", "Idukki", "Ernakulam", "Thrissur", "Palakkad", "Malappuram", "Kozhikode", "Wayanad", "Kannur", "Kasargod"]
MODES = ["Bus", "Train", "Flight", "Cab"]
BUS_NAMES = ["KSRTC", "Private Express", "City Bus", "Fast Passenger"]
TRAIN_NAMES = ["Jan Shatabdi", "Intercity Express", "Rajdhani Express", "Garib Rath"]
FLIGHT_NAMES = ["Indigo 6E", "Air India AI", "SpiceJet SG", "GoAir G8"]
CAB_NAMES = ["Ola Mini", "Uber Go", "Ola Prime", "Uber Premier"]

# Parameters for fares
BASE_FARE = 50
CAB_BASE_FARE = 12  # per km
FLIGHT_ECONOMY_MIN = 4000
FLIGHT_ECONOMY_MAX = 9000
BUS_MIN_FARE = 200
BUS_MAX_FARE = 600

# Helper functions
def generate_random_time():
    """Generates a random departure time within a 24-hour period."""
    hour = random.randint(0, 23)
    minute = random.choice([0, 15, 30, 45])
    return hour, minute

def calculate_duration(distance, speed_range):
    """Calculates duration in minutes based on speed range per km."""
    speed = random.uniform(*speed_range)
    return int(distance * speed)

def generate_base_fare(distance, mode, duration, expected_duration_range):
    """Generates base fare based on the mode of transport and duration."""
    if mode == "Train":
        base_fare = BASE_FARE * distance / 100
    elif mode == "Cab":
        base_fare = CAB_BASE_FARE * distance
    elif mode == "Flight":
        base_fare = random.randint(FLIGHT_ECONOMY_MIN, FLIGHT_ECONOMY_MAX)
    elif mode == "Bus":
        base_fare = random.randint(BUS_MIN_FARE, BUS_MAX_FARE)

    # Calculate expected duration for this mode
    expected_duration = calculate_duration(distance, expected_duration_range)
    
    # Adjust the fare based on the actual duration compared to expected duration
    if duration < expected_duration:
        # If the journey is faster (less time), increase the fare by 10%
        base_fare *= 1.1
    elif duration > expected_duration:
        # If the journey is slower (more time), decrease the fare by 10%
        base_fare *= 0.9
    
    return base_fare

def generate_transport_name(mode):
    """Generates a realistic name for the transport service based on the mode."""
    if mode == "Bus":
        return random.choice(BUS_NAMES)
    elif mode == "Train":
        return random.choice(TRAIN_NAMES)
    elif mode == "Flight":
        return random.choice(FLIGHT_NAMES)
    elif mode == "Cab":
        return random.choice(CAB_NAMES)

# Generate synthetic data
def generate_synthetic_data(num_entries=1000):
    data = []
    
    # List of districts where flights are available
    flight_districts = ["Thiruvananthapuram", "Ernakulam", "Kozhikode", "Kannur"]

    # Generate transport options for all district pairs
    for start in DISTRICTS:
        for end in DISTRICTS:
            if start == end:
                continue
            distance = get_distance(start, end, distance_matrix)
            if distance is None:
                continue  # Skip if distance is not found in the matrix

            # Exclude modes based on destination constraints
            available_modes = MODES.copy()

            # Flights only between specific districts
            if start not in flight_districts or end not in flight_districts:
                available_modes.remove("Flight")  # Remove flight if not between valid districts
            
            # No trains in Wayanad and Idukki
            if start in ["Wayanad", "Idukki"] or end in ["Wayanad", "Idukki"]:
                available_modes.remove("Train")  # Remove train if either district is Wayanad or Idukki

            for _ in range(num_entries):
                mode = random.choice(available_modes)
                transport_name = generate_transport_name(mode)
                dept_hour, dept_minute = generate_random_time()
                
                # Calculate journey duration and base fare
                if mode == "Bus":
                    duration = calculate_duration(distance, (1.5, 2))  # 1.5-2 mins per km
                    expected_duration_range = (1.5, 2)
                elif mode == "Train":
                    duration = calculate_duration(distance, (0.8, 1.2))  # 0.8-1.2 mins per km
                    expected_duration_range = (0.8, 1.2)
                elif mode == "Flight":
                    duration = calculate_duration(distance, (0.5, 0.6))  # faster flights
                    expected_duration_range = (0.5, 0.6)
                elif mode == "Cab":
                    duration = calculate_duration(distance, (1.2, 1.5))  # 1.2-1.5 mins per km
                    expected_duration_range = (1.2, 1.5)

                arr_time = (datetime(2024, 1, 1, dept_hour, dept_minute) + timedelta(minutes=duration))
                arr_hour, arr_minute = arr_time.hour, arr_time.minute
                
                base_fare = generate_base_fare(distance, mode, duration, expected_duration_range)
                
                # Add row to data
                row = {
                    "Start District": start,
                    "End District": end,
                    "Mode": mode,
                    "Transport Name": transport_name,
                    "Dept Hour": dept_hour,
                    "Dept Minute": dept_minute,
                    "Arr Hour": arr_hour,
                    "Arr Minute": arr_minute,
                    "Duration (min)": duration,
                    "Distance (km)": distance,
                    "Base Fare": base_fare,
                }
                data.append(row)
    
    # Write data to a CSV file
    with open("synthetic_transport_data.csv", "w", newline="") as csvfile:
        fieldnames = list(data[0].keys())
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    print("Synthetic data generated and saved to synthetic_transport_data.csv")

# Run the data generation
generate_synthetic_data()
