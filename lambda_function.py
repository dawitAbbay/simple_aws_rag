
import json
import boto3
import os
import base64
import hashlib
from typing import List, Dict
from datetime import datetime

# Initialize AWS clients
bedrock = boto3.client('bedrock-runtime', region_name=os.environ['REGION'])
s3 = boto3.client('s3')
dynamodb = boto3.resource('dynamodb')

# Environment variables
DOCUMENTS_BUCKET = os.environ['DOCUMENTS_BUCKET']
VECTORS_TABLE = os.environ['VECTORS_TABLE']


def handler(event, context):
    """Main Lambda handler for RAG processing"""

    print(f"Received event: {json.dumps(event)}")

    # Get the path to determine which endpoint was called
    path = event.get('path', '')

    try:
        if '/upload' in path:
            return handle_upload(event)
        elif '/chat' in path:
            return handle_chat(event)
        else:
            return {
                'statusCode': 404,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Endpoint not found'})
            }

    except Exception as e:
        print(f"Error in handler: {str(e)}")
        import traceback
        print(f"Traceback: {traceback.format_exc()}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': str(e)})
        }


def extract_text_from_file(decoded_content: bytes, file_name: str, file_type: str) -> str:
    """Extract text from various file formats"""

    print(f"Extracting text from {file_name} (type: {file_type})")

    # Handle PDFs
    if file_type == 'application/pdf' or file_name.lower().endswith('.pdf'):
        print("PDF detected - not supported yet")
        return f"[PDF Document: {file_name}] - PDF text extraction not yet implemented. Please upload a .txt or .md file for now."

    # Handle text files with various encodings
    elif 'text' in file_type or file_name.lower().endswith(('.txt', '.md', '.csv')):
        print("Text file detected - trying different encodings")

        # Try common encodings in order
        encodings_to_try = ['utf-8', 'latin-1',
                            'windows-1252', 'ascii', 'iso-8859-1']

        for encoding in encodings_to_try:
            try:
                text = decoded_content.decode(encoding)
                print(f"Successfully decoded as {encoding}")
                return text
            except (UnicodeDecodeError, LookupError) as e:
                print(f"{encoding} decoding failed: {str(e)}")
                continue

        # If all encodings fail, use utf-8 with error replacement
        print("All encodings failed, using UTF-8 with error replacement")
        text = decoded_content.decode('utf-8', errors='replace')
        return text

    else:
        print(f"File type {file_type} - attempting text extraction")
        try:
            text = decoded_content.decode('utf-8', errors='replace')
            print("Treating as text file with UTF-8")
            return text
        except Exception as e:
            raise ValueError(
                f"Cannot process file type: {file_type}. Please upload a .txt, .md, or .csv file.")


def handle_upload(event):
    """Handle document upload and processing"""

    try:
        body = json.loads(event.get('body', '{}'))
        file_content = body.get('file_content', '')
        file_name = body.get('file_name', 'document.txt')
        file_type = body.get('file_type', 'text/plain')

        print(f"Upload request - File: {file_name}, Type: {file_type}")

        if not file_content:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'No file content provided'})
            }

        # Decode base64 content
        try:
            if file_content.startswith('data:'):
                file_content = file_content.split(',')[1]

            decoded_content = base64.b64decode(file_content)
            text_content = extract_text_from_file(
                decoded_content, file_name, file_type)

            print(f"Extracted {len(text_content)} characters of text")

        except Exception as e:
            print(f"Error processing file: {str(e)}")
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': f'Failed to process file: {str(e)}'})
            }

        if not text_content or not text_content.strip():
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'File is empty or contains no text'})
            }

        # Check for unsupported format messages
        if text_content.startswith('[') and 'not yet implemented' in text_content:
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': text_content})
            }

        # Generate document ID
        doc_id = hashlib.md5(
            f"{file_name}_{datetime.now().isoformat()}".encode()).hexdigest()[:12]
        print(f"Document ID: {doc_id}")

        # Save to S3
        s3_key = f"documents/{doc_id}/{file_name}"
        try:
            s3.put_object(
                Bucket=DOCUMENTS_BUCKET,
                Key=s3_key,
                Body=decoded_content,
                ContentType=file_type
            )
            print(f"Saved to S3: {s3_key}")
        except Exception as e:
            print(f"S3 save error: {str(e)}")
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': f'Failed to save to S3: {str(e)}'})
            }

        # Chunk and process
        chunks = chunk_text(text_content)
        print(f"Created {len(chunks)} chunks")

        table = dynamodb.Table(VECTORS_TABLE)
        processed_chunks = 0
        failed_chunks = 0

        for i, chunk in enumerate(chunks):
            try:
                if not chunk.strip():
                    continue

                # Get embedding using Titan
                embedding = get_embedding(chunk)

                if not embedding:
                    failed_chunks += 1
                    continue

                # Store in DynamoDB
                table.put_item(
                    Item={
                        'document_id': doc_id,
                        'chunk_id': f'chunk_{i:04d}',
                        'text': chunk,
                        'embedding': json.dumps(embedding),
                        'metadata': json.dumps({
                            'filename': file_name,
                            'chunk_index': i,
                            'total_chunks': len(chunks),
                            's3_key': s3_key
                        }),
                        'created_at': datetime.now().isoformat()
                    }
                )
                processed_chunks += 1

            except Exception as e:
                print(f"Error processing chunk {i}: {str(e)}")
                failed_chunks += 1

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'message': 'Document uploaded successfully',
                'document_id': doc_id,
                'chunks_processed': processed_chunks,
                'chunks_failed': failed_chunks,
                'filename': file_name
            })
        }

    except Exception as e:
        print(f"Upload error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Upload failed: {str(e)}'})
        }


def handle_chat(event):
    """Handle chat queries"""

    try:
        body = json.loads(event.get('body', '{}'))
        user_query = body.get('query', '')

        if not user_query.strip():
            return {
                'statusCode': 400,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Query cannot be empty'})
            }

        print(f"Chat query: {user_query}")

        # Get embedding for query
        query_embedding = get_embedding(user_query)

        if not query_embedding:
            return {
                'statusCode': 500,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({'error': 'Failed to create query embedding'})
            }

        # Search vectors
        similar_chunks = search_vectors(query_embedding)
        context_text = retrieve_context(similar_chunks)

        if not context_text:
            return {
                'statusCode': 200,
                'headers': {
                    'Content-Type': 'application/json',
                    'Access-Control-Allow-Origin': '*'
                },
                'body': json.dumps({
                    'response': "I don't have any documents to answer your question. Please upload some documents first.",
                    'sources': []
                })
            }

        # Generate response using Amazon Titan Text
        response = generate_response(user_query, context_text)

        return {
            'statusCode': 200,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({
                'response': response,
                'sources': similar_chunks
            })
        }

    except Exception as e:
        print(f"Chat error: {str(e)}")
        return {
            'statusCode': 500,
            'headers': {
                'Content-Type': 'application/json',
                'Access-Control-Allow-Origin': '*'
            },
            'body': json.dumps({'error': f'Chat failed: {str(e)}'})
        }


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    """Split text into overlapping chunks"""
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        chunks.append(chunk)
        start = end - overlap

        if end >= len(text):
            break

    return chunks


def get_embedding(text: str) -> List[float]:
    """Get embeddings using Amazon Titan Embeddings G1 - Text (v1)"""
    if not text or not text.strip():
        return []

    try:
        print(f"Getting embedding for text length: {len(text)}")

        response = bedrock.invoke_model(
            modelId="amazon.titan-embed-text-v1",
            accept="application/json",
            contentType="application/json",
            body=json.dumps({
                "inputText": text.strip()
            })
        )

        result = json.loads(response["body"].read())
        embedding = result.get("embedding", [])
        print(f"Got embedding dimension: {len(embedding)}")
        return embedding

    except Exception as e:
        print(f"Embedding error: {str(e)}")
        return []

def search_vectors(query_embedding: List[float]) -> List[Dict]:
    """Search for similar vectors in DynamoDB"""

    try:
        table = dynamodb.Table(VECTORS_TABLE)
        response = table.scan(Limit=5)
        items = response.get('Items', [])
        print(f"Found {len(items)} items")
        return items

    except Exception as e:
        print(f"Search error: {str(e)}")
        return []


def retrieve_context(chunks: List[Dict]) -> str:
    """Retrieve document context from chunks"""

    context_parts = []
    for chunk in chunks:
        if 'text' in chunk and chunk['text'].strip():
            context_parts.append(chunk['text'])

    context = "\n\n".join(context_parts)
    print(f"Context length: {len(context)}")
    return context


def generate_response(query: str, context: str) -> str:
    """Generate response using Amazon Titan Text Express (Cheaper AWS Model!)"""

    try:
        # Titan has a different prompt format than Claude
        prompt = f"""Answer the following question based on the provided context. If you cannot answer based on the context, say so.

Context:
{context}

Question: {query}

Answer:"""

        print(f"Generating response with Titan Text Express")

        # Using Amazon Titan Text Express - AWS's own model (cheaper!)
        response = bedrock.invoke_model(
            # or 'amazon.titan-text-lite-v1' for even cheaper
            modelId='amazon.titan-text-express-v1',
            body=json.dumps({
                'inputText': prompt,
                'textGenerationConfig': {
                    'maxTokenCount': 512,
                    'temperature': 0.7,
                    'topP': 0.9,
                    'stopSequences': []
                }
            })
        )

        result = json.loads(response['body'].read())

        # Titan returns results differently than Claude
        answer = result.get('results', [{}])[0].get(
            'outputText', 'No response generated')

        print(f"Generated response length: {len(answer)}")
        return answer.strip()

    except Exception as e:
        print(f"Error generating response: {str(e)}")
        # If Titan Text fails, provide a helpful error message
        if "don't have access" in str(e).lower():
            return "Error: Amazon Titan Text model is not enabled. Please enable it in Bedrock console."
        return f"Sorry, I encountered an error: {str(e)}"