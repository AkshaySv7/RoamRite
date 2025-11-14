import spacy
from transformers import pipeline
import re

# Load the spaCy language model
nlp = spacy.load("en_core_web_sm")

# Load the transformer NER model
ner_model = pipeline("ner", model="dbmdz/bert-large-cased-finetuned-conll03-english")

def get_intent_and_entities(user_input):
    """
    Recognizes the user's intent and extracts entities like location and duration.
    """
    # Initialize intent and entities
    intent = None
    entities = {"location": None, "duration": None}
    
    # Detect intent using keywords in user input
    if "itinerary" in user_input or "days" in user_input:
        intent = "itinerary_request"
    elif "places to visit" in user_input:
        intent = "places_to_visit"

    # Extract entities with the transformer NER model
    ner_results = ner_model(user_input)
    print("NER Results:", ner_results)  # Debug: Print the model output to inspect labels

    # Variables to accumulate tokens for each entity type
    current_location = ""
    in_location_entity = False

    # Iterate through NER results and reconstruct full location entity
    for entity in ner_results:
        word = entity["word"].replace("##", "")  # Remove the '##' prefix

        if entity["entity"] in ["B-LOC", "I-LOC"]:
            if not in_location_entity:
                current_location += word  # Start a new location entity
                in_location_entity = True
            else:
                current_location += word  # Append to the existing entity
        else:
            in_location_entity = False

    # Assign accumulated location entity, or None if empty
    entities["location"] = current_location if current_location else None

    # Extract duration using regex as a fallback
    duration_match = re.search(r'(\d+[\s-]?(day|days))', user_input, re.IGNORECASE)
    if duration_match:
        entities["duration"] = duration_match.group()

    return intent, entities


