# route_optimizer.py

import pandas as pd
import numpy as np

# Load transport and distance matrix data
transport_data = pd.read_csv("transport_data.csv")
distance_matrix = pd.read_csv("distance_matrix.csv", index_col="district")

# Dictionary to map districts to row indices
districts = distance_matrix.index.tolist()
district_index = {district: i for i, district in enumerate(districts)}

def dijkstra(source, destination):
    # Convert source and destination into indices
    source_index = district_index.get(source)
    destination_index = district_index.get(destination)

    # Initialize distances and visited sets
    distances = [float('inf')] * len(districts)
    previous_nodes = [None] * len(districts)
    distances[source_index] = 0

    unvisited = set(range(len(districts)))

    while unvisited:
        # Get the unvisited node with the smallest distance
        current_index = min(unvisited, key=lambda index: distances[index])

        if current_index == destination_index or distances[current_index] == float('inf'):
            break

        unvisited.remove(current_index)

        # Update distances for neighbors
        current_district = districts[current_index]
        for neighbor_district in districts:
            distance = distance_matrix.loc[current_district, neighbor_district]
            neighbor_index = district_index[neighbor_district]
            if neighbor_index in unvisited and distance > 0:  # Ensure a route exists
                new_distance = distances[current_index] + distance
                if new_distance < distances[neighbor_index]:
                    distances[neighbor_index] = new_distance
                    previous_nodes[neighbor_index] = current_index

    # Backtrack the path from destination to source
    path = []
    current = destination_index
    while current is not None:
        path.insert(0, districts[current])
        current = previous_nodes[current]

    # Filter transport data for optimized routes
    if distances[destination_index] < float('inf'):
        return {
            "distance": distances[destination_index],
            "path": path,
            "transport_options": get_transport_options(source, destination)
        }
    else:
        return {"error": "No route available"}

def get_transport_options(source, destination):
    # Filter transport options between source and destination
    options = transport_data[
        (transport_data['Start District'] == source) &
        (transport_data['End District'] == destination)
    ]
    return options.to_dict(orient="records")
