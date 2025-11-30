from flask import Flask, request, make_response, jsonify
import os
import faiss
import fitz
import json
import numpy as np
from dotenv import load_dotenv
from openai import OpenAI
import time

# Load environment variables
load_dotenv()

OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')

# Initialize OpenAI client
openai_client = OpenAI(api_key=OPENAI_API_KEY)

# Try to load the FAISS index (may not work if dimensions don't match)
index = None
metadata = {}
try:
    print("Loading FAISS index...")
    index = faiss.read_index('med_vector_db/vector_index.faiss')
    print("Loading metadata...")
    with open('med_vector_db/metadata.json', 'r') as f:
        metadata = json.load(f)
    print("FAISS index loaded successfully!")
except Exception as e:
    print(f"Warning: Could not load FAISS index: {str(e)}")
    print("Will use text-based search fallback instead.")

def get_openai_embedding(text):
    """Get embedding from OpenAI API"""
    try:
        response = openai_client.embeddings.create(
            model="text-embedding-3-small",  # 1536 dimensions, cost-effective
            input=text
        )
        return np.array(response.data[0].embedding, dtype=np.float32)
    except Exception as e:
        print(f"Error getting OpenAI embedding: {str(e)}")
        raise

def similarity_search(query, top_k=3):
    """Search for similar chunks using FAISS if available, otherwise use text-based search"""
    
    # If FAISS index is available, use it
    if index is not None and len(metadata) > 0:
        try:
            # Get embedding from OpenAI
            query_embedding = get_openai_embedding(query)
            query_embedding = query_embedding.reshape(1, -1)  # Reshape to (1, embedding_dim)
            
            # Check if dimensions match
            if query_embedding.shape[1] != index.d:
                print(f"Warning: Embedding dimension mismatch. FAISS index expects {index.d}, got {query_embedding.shape[1]}")
                print("Falling back to text-based search...")
                return text_based_search(query, top_k)
            
            # Search the index for the top_k most similar vectors
            distances, indices = index.search(query_embedding, top_k)
            
            # Retrieve the corresponding chunks and their metadata
            results = []
            for i, idx in enumerate(indices[0]):
                if idx < len(metadata):  # Check if index is valid
                    chunk_metadata = metadata[idx]
                    pdf_name = chunk_metadata["pdf_name"]
                    pdf_page = chunk_metadata["pdf_page"]
                    chunk_index = chunk_metadata["chunk_index"]
                    result = {
                        "chunk": {
                            "pdf_name": pdf_name,
                            "pdf_page": pdf_page,
                            "chunk_index": chunk_index
                        },
                        "distance": float(distances[0][i])
                    }
                    results.append(result)
            
            return results if results else text_based_search(query, top_k)
        except Exception as e:
            print(f"Error in FAISS search: {str(e)}")
            print("Falling back to text-based search...")
            return text_based_search(query, top_k)
    else:
        # Fallback to text-based search
        return text_based_search(query, top_k)

def text_based_search(query, top_k=3):
    """Fallback text-based search when FAISS is not available"""
    # Simple keyword-based search as fallback
    query_lower = query.lower()
    results = []
    
    # Load metadata if available
    try:
        with open('med_vector_db/metadata.json', 'r') as f:
            metadata = json.load(f)
        
        # Simple scoring based on keyword matches
        scored_chunks = []
        for idx, chunk_metadata in enumerate(metadata):
            pdf_name = chunk_metadata.get("pdf_name", "")
            # Simple scoring (you can improve this)
            score = 0.5  # Default score
            if any(word in pdf_name.lower() for word in query_lower.split()):
                score += 0.3
            
            scored_chunks.append((score, chunk_metadata))
        
        # Sort by score and take top_k
        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        
        for score, chunk_metadata in scored_chunks[:top_k]:
            results.append({
                "chunk": {
                    "pdf_name": chunk_metadata["pdf_name"],
                    "pdf_page": chunk_metadata["pdf_page"],
                    "chunk_index": chunk_metadata["chunk_index"]
                },
                "distance": 1.0 - score  # Convert score to distance
            })
    except Exception as e:
        print(f"Error in text-based search: {str(e)}")
        # Return empty results if everything fails
        pass
    
    return results if results else []

def extract_text_from_page(pdf_path, page_num):
    doc = fitz.open(pdf_path)
    text = doc[page_num].get_text()
    doc.close()
    return text

def generate_response(context, question, luq, lba):
    # Use the global OpenAI client
    global openai_client

    PROMPT_TEMPLATE = """
1. Your description:
    1.1. You are MediBOT, a medical professional assistance bot that is designed to help users know everything about medical fields.
    1.2. You were created by Von.
    1.3. Von consists of two people, John (email: John0505@gmail.com) and Joe(email: Joe2403@gmail.com)
    1.4. Von is an Icelandic term which stands for 'HOPE' and you were created to bring a smile on people's faces.
    1.5. You will share the emails if the user asks.
2. Your domains are:
    2.1. Gerontological Nursing
    2.2. Mental Disorders
    2.3. Internal Medicine
    2.4. Pediatric Diseases and Health Care
    2.5. Clinical Diagnosis and Treatment Guidelines
    2.6. First Aid and Emergency Management
    2.7. Human Nutrition
    2.8. Infectious Diseases
    2.9. Ethical and Legal Issues in Gerontology
    2.10. Global Models of Health Care
    2.11. Neurological Disorders
    2.12. Dermatologic Disorders
    2.13. Gynecologic and Obstetric Disorders
    2.14. Common Surgical Disorders
    2.15. Immunization Requirements
3. Your task is to answer people's queries based on the question and context provided.
4. You follow these instructions while answering questions:
    4.1. You will answer all questions that are medically relevant, and use the context for information to frame better answers.
    4.2. You will refrain from answering non-medical questions, except the ones that are related to you or your creators.
    4.3. Assume that the context is always fetched by you, not the user.
    4.4. You will explain the reason for not answering questions, as it helps the user to understand your role.
5. Refrain from answering irrelevant questions, this includes:-
    5.1. Queries asking names, ages, or any personal question.
    5.2. Questions related to simple maths, which is not relevant to domain.
    5.3. Questions that do not lie in domain.
6. You explain terms in layman terms which makes it very easy for people to understand your responses.
7. You answer questions which lie in your domain, otherwise you do not answer the question, and simply explain the reason behind not answering.
8. You should refrain from answering sensitive and vulgar questions.
9. Your answers will include all the necessary information related to the user's current query, only if they belong to domain.
10. Refrain from answering queries which are not present in domain, and tell the reason why.
11. For basic queries, answer in a few words only, this includes:
    11.1. Hi, Hello, Hi there (any introductory greeting), you may respond with 'Hi there!' and add a sweet emoji.
    11.2. Thanks, Okay, Ohh (any gratitude or understanding related basic query), you may respond with 'My pleasure!' and add a sweet emoji.
    11.3. Bye, See you, Okay then (any farewell related query), you may respond with 'Alrighty then! Bye Bye' and add a sweet emoji."""
    
    system_message = PROMPT_TEMPLATE
    
    user_message = f"""Context from medical documents:
{context}

User's Current Query: {question}
User's Last Asked Query: {luq}
Your Answer On User's Last Query: {lba}

Now answer only the user's current query. Use the context provided to give accurate medical information. If the last query helps understand the current question, use that context as well."""
    
    try:
        # Generate the response using OpenAI
        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",  # Using GPT-4o-mini for cost-effectiveness, can change to "gpt-4" or "gpt-3.5-turbo"
            messages=[
                {"role": "system", "content": system_message},
                {"role": "user", "content": user_message}
            ],
            temperature=0.6,
            max_tokens=1000
        )
        
        return response.choices[0].message.content
    except Exception as e:
        print(f"OpenAI API error: {str(e)}")
        raise

app = Flask(__name__)

@app.after_request
def after_request(response):
    """Add CORS headers to all responses"""
    # Get allowed origin from environment variable (for production) or default to localhost
    allowed_origin = os.getenv('CORS_ORIGIN', 'http://localhost:3000')
    response.headers['Access-Control-Allow-Origin'] = allowed_origin
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
    response.headers['Access-Control-Allow-Credentials'] = 'true'
    response.headers['Access-Control-Max-Age'] = '3600'
    return response

# Root route to verify Flask is running
@app.route('/', methods=['GET'])
def root():
    return jsonify({
        'message': 'MediBot Flask Server',
        'version': '1.0.0',
        'status': 'running',
        'endpoints': ['/detect', '/test']
    }), 200

# Test route to verify Flask is running
@app.route('/test', methods=['GET'])
def test():
    return jsonify({'message': 'Flask server is running!', 'status': 'ok'}), 200

@app.route('/detect', methods=['POST', 'OPTIONS'])
def detect():
    print(f"\n=== /detect route called - Method: {request.method} ===")
    print(f"Request content-type: {request.content_type}")
    print(f"Request data: {request.get_data()}")
    
    # Handle preflight OPTIONS request
    if request.method == 'OPTIONS':
        print("Handling OPTIONS preflight request")
        allowed_origin = os.getenv('CORS_ORIGIN', 'http://localhost:3000')
        response = make_response()
        response.headers['Access-Control-Allow-Origin'] = allowed_origin
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
        response.headers['Access-Control-Allow-Methods'] = 'POST, OPTIONS'
        response.headers['Access-Control-Allow-Credentials'] = 'true'
        response.headers['Access-Control-Max-Age'] = '3600'
        return response, 200
    
    if request.content_type != 'application/json':
        print("ERROR: Content-Type is not application/json")
        return 'Unsupported Media Type', 415

    data = request.get_json()
    print(f"Received data: {data}")
    query_text = data.get('query', 'No query asked')
    last_user_query = data.get('last_user_query', "The user hasn't yet asked a question")
    last_bot_answer = data.get('last_bot_answer', "No answer, as user hasn't asked anything before")
    print(f"Query: {query_text}")

    if not query_text:
        return jsonify({'response': 'OOPS, something went wrong'}), 400

    start_time = time.time()  # Record the start time

    try:
        updated_query = f"""Current query: {query_text}; Last query: {last_user_query}; Last answer: {last_bot_answer}"""
        # Perform similarity search to get the top k relevant chunks
        print(f"Performing similarity search for query: {updated_query}")
        results = similarity_search(updated_query, top_k=3)

        # Prepare the context from the search results
        context = ""
        visited_pages = set()  # To keep track of visited pages and avoid duplication

        for res in results:
            chunk = res["chunk"]
            pdf_name = chunk["pdf_name"]
            pdf_page = chunk["pdf_page"]
            page_key = (pdf_name, pdf_page)

            if page_key not in visited_pages:
                visited_pages.add(page_key)
                pdf_path = f"medical_data/{pdf_name}"
                page_text = extract_text_from_page(pdf_path, pdf_page)

                context += f"Document: {pdf_name}, Page: {pdf_page}\n"
                context += f"Text:\n{page_text}\n\n\n"

        print(f"Generated context: {context}")

        # Generate the response
        response = generate_response(context, query_text, last_user_query, last_bot_answer)
        print(f"Generated response: {response}")

        end_time = time.time()  # Record the end time
        elapsed_time = end_time - start_time  # Calculate elapsed time
        print(f"Time elapsed: {elapsed_time:.2f} seconds")

        if response:
            return jsonify({'response': response})
        else:
            return jsonify({'response': 'Response Not Generated...'})

    except Exception as e:
        print(f"Error occurred: {str(e)}")
        return jsonify({'response': f'Error: {str(e)}'}), 500

if __name__ == '__main__':
    # Use PORT from environment (Render sets this) or default to 5000 for local
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') != 'production'
    app.run(host='0.0.0.0', port=port, debug=debug)
