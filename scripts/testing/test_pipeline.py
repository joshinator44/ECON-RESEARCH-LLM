#!/usr/bin/env python3
"""
Test script for left-tail analysis pipeline.
Run this locally to validate before deploying to Oscar.
"""

import os
import json
import sys
from pathlib import Path

def check_environment():
    """Check that required packages and files are available."""
    print("🔍 Checking environment...")
    
    # Check Python version
    py_version = sys.version_info
    print(f"  Python: {py_version.major}.{py_version.minor}.{py_version.micro}")
    if py_version.major < 3 or py_version.minor < 8:
        print("  ⚠️  Python 3.8+ recommended")
    
    # Check required packages
    required_packages = {
        'openai': None,
        'pandas': None,
        'tqdm': None,
        'tiktoken': None,
        'fitz': 'pymupdf',
        'dotenv': 'python-dotenv'
    }
    
    missing = []
    for package, pip_name in required_packages.items():
        try:
            __import__(package)
            print(f"  ✅ {package} installed")
        except ImportError:
            pip_name = pip_name or package
            missing.append(pip_name)
            print(f"  ❌ {package} missing (install with: pip install {pip_name})")
    
    # Check API key
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        print(f"  ✅ OpenAI API key set ({len(api_key)} chars)")
    else:
        print("  ❌ OPENAI_API_KEY not set")
        missing.append("API_KEY")
    
    return len(missing) == 0


def test_basic_extraction():
    """Test extraction on a sample text."""
    print("\n🧪 Testing basic extraction...")
    
    # Sample analyst text with risks
    sample_text = """
    We maintain our Overweight rating on UBER with a price target of $75. 
    However, we see several downside risks that could pressure the stock:
    
    1. Regulatory headwinds could intensify, particularly in California where 
    Prop 22 faces ongoing legal challenges. A negative ruling could force a 
    complete business model change. We see a 30% probability of adverse regulatory 
    outcomes in the next 12 months.
    
    2. Competition from Tesla's robotaxi initiative poses a long-term threat. 
    If Tesla successfully launches, our bear case scenario sees UBER trading 
    at $35-40, a 50% downside from current levels.
    
    3. Margin compression from driver incentives remains a key concern. If take 
    rates fall below 20%, we would revisit our valuation framework.
    
    In our worst-case scenario combining regulatory setbacks and intense competition,
    we see downside to $30, though we assign only a 15% probability to this outcome.
    """
    
    # Create test chunk
    test_chunk = {
        "doc_id": "test_doc_001",
        "ticker": "UBER",
        "section": "Risk Assessment",
        "text": sample_text,
        "years_mentioned": [2024]
    }
    
    # Save as test file
    test_dir = Path(__file__).parent.parent.parent / "data" / "chunks"
    test_dir.mkdir(parents=True, exist_ok=True)
    test_file = test_dir / "test_chunk.jsonl"
    with open(test_file, "w") as f:
        f.write(json.dumps(test_chunk) + "\n")
    
    print(f"  Created test file: {test_file}")
    
    # Try to run analyzer
    try:
        # Only import if environment check passed
        import sys
        sys.path.insert(0, str(Path(__file__).parent.parent / "analysis"))
        from left_tail_analyzer import extract_price_from_text, parse_llm_json
        
        # Test price extraction regex
        prices = extract_price_from_text(sample_text)
        print(f"  Found {len(prices)} price targets via regex")
        for p in prices[:3]:
            print(f"    ${p['price']}: {p['context'][:50]}...")
        
        return True
        
    except ImportError as e:
        print(f"  ❌ Could not import analyzer: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Test failed: {e}")
        return False


def test_with_existing_chunks():
    """Test with actual Uber chunks if available."""
    print("\n📂 Checking for existing chunk files...")
    
    chunks_dir = Path(__file__).parent.parent.parent / "data" / "chunks"
    chunk_files = list(chunks_dir.glob("uber*.jsonl")) if chunks_dir.exists() else []
    
    if not chunk_files:
        print(f"  No Uber chunk files found in {chunks_dir}")
        return False
    
    for cf in chunk_files:
        # Count chunks
        with open(cf, "r") as f:
            lines = f.readlines()
        print(f"  ✅ {cf.name}: {len(lines)} chunks")
        
        # Sample first chunk
        if lines:
            first = json.loads(lines[0])
            print(f"     Doc: {first.get('doc_id', 'unknown')[:40]}...")
            print(f"     Section: {first.get('section', 'unknown')}")
    
    return True


def test_api_call():
    """Test a minimal API call to OpenAI."""
    print("\n🌐 Testing OpenAI API connection...")
    
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        print("  ⚠️  Skipping - no API key set")
        return False
    
    try:
        from openai import OpenAI
        
        client = OpenAI(api_key=api_key)
        
        # Minimal test
        response = client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": "Say 'API working' in 3 words exactly"}],
            max_tokens=10,
            temperature=0
        )
        
        result = response.choices[0].message.content.strip()
        print(f"  API Response: {result}")
        print("  ✅ API connection successful")
        
        # Check usage
        if hasattr(response, 'usage'):
            tokens = response.usage.total_tokens
            print(f"  Tokens used: {tokens}")
        
        return True
        
    except Exception as e:
        print(f"  ❌ API call failed: {e}")
        if "insufficient_quota" in str(e):
            print("  💡 Check your OpenAI account has credits")
        elif "invalid_api_key" in str(e):
            print("  💡 Verify your API key is correct")
        return False


def generate_sample_slurm():
    """Generate a simple SLURM test script."""
    print("\n📝 Generating sample SLURM script...")
    
    script = """#!/bin/bash
#SBATCH --job-name=test_left_tail
#SBATCH --output=test_left_tail_%j.out
#SBATCH --time=00:30:00
#SBATCH --mem=4G
#SBATCH --cpus-per-task=2

echo "Test job starting at $(date)"
module load python/3.11

# Your test commands here
python left_tail_analyzer.py \\
    --chunks test_chunk.jsonl \\
    --year 2024 \\
    --ticker UBER \\
    --out_json test_output.json \\
    --out_csv test_output.csv

echo "Job completed at $(date)"
"""
    
    with open("test_slurm.sh", "w") as f:
        f.write(script)
    
    print("  ✅ Created test_slurm.sh")
    print("  Submit on Oscar with: sbatch test_slurm.sh")
    

def main():
    print("="*60)
    print("LEFT-TAIL ANALYSIS PIPELINE - LOCAL TEST")
    print("="*60)
    
    # Run tests
    env_ok = check_environment()
    
    if not env_ok:
        print("\n⚠️  Fix environment issues before proceeding")
        print("\nInstall missing packages:")
        print("  pip install openai pymupdf pandas tiktoken tqdm python-dotenv")
        print("\nSet API key:")
        print("  export OPENAI_API_KEY='your-key-here'")
        return
    
    basic_ok = test_basic_extraction()
    chunks_ok = test_with_existing_chunks() 
    api_ok = test_api_call()
    
    generate_sample_slurm()
    
    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)
    print(f"  Environment: {'✅' if env_ok else '❌'}")
    print(f"  Basic extraction: {'✅' if basic_ok else '❌'}")
    print(f"  Chunk files: {'✅' if chunks_ok else '❌'}")
    print(f"  API connection: {'✅' if api_ok else '❌'}")
    
    if env_ok and basic_ok:
        print("\n✅ Ready to run left-tail analysis!")
        print("\nNext steps:")
        print("1. Test locally:")
        print("   python left_tail_analyzer.py --chunks uber_chunks_2024.jsonl --year 2024 --ticker UBER --out_json test.json --out_csv test.csv")
        print("\n2. Deploy to Oscar:")
        print("   scp *.py username@ssh.ccv.brown.edu:~/scratch/analyst_llm/")
        print("   ssh username@ssh.ccv.brown.edu")
        print("   sbatch run_left_tail_oscar.sh")
    else:
        print("\n❌ Some tests failed - see above for details")


if __name__ == "__main__":
    main()