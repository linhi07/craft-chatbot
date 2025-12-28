#!/usr/bin/env python3
"""
Script to generate embeddings for all villages.

Run from the craft-chatbot directory:
    python -m app.scripts.generate_embeddings

Options:
    --all       Generate for all villages (default)
    --missing   Only generate for villages with NULL embeddings
"""
import sys
import argparse


def main():
    parser = argparse.ArgumentParser(description="Generate village embeddings")
    parser.add_argument(
        "--missing", 
        action="store_true", 
        help="Only generate for villages with NULL embeddings"
    )
    args = parser.parse_args()
    
    print("🚀 Starting embedding generation...")
    print("=" * 50)
    
    # Import here to ensure proper module loading
    from app.services.embeddings import generate_all_embeddings, generate_missing_embeddings
    
    if args.missing:
        print("Mode: Generate MISSING embeddings only")
        count = generate_missing_embeddings()
    else:
        print("Mode: Generate ALL embeddings")
        count = generate_all_embeddings()
    
    print("=" * 50)
    print(f"✅ Done! Generated {count} embeddings.")


if __name__ == "__main__":
    main()
