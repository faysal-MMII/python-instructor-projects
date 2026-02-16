from review_analyzer import analyze_review, print_analysis

def main():
    print("\n📝 CUSTOM REVIEW ANALYZER")
    print("="*70)
    print("Enter a product review to analyze (or 'quit' to exit)")
    print("="*70)
    
    while True:
        print("\nPaste your review (press Enter twice when done):")
        lines = []
        while True:
            line = input()
            if line:
                lines.append(line)
            else:
                if lines:
                    break
        
        review_text = "\n".join(lines)
        
        if review_text.lower() == 'quit':
            print("\nGoodbye!")
            break
        
        if not review_text.strip():
            print("Empty review. Please try again.")
            continue
        
        print("\n🔄 Analyzing review...")
        
        try:
            analysis = analyze_review(review_text)
            print_analysis(review_text, analysis)
        except Exception as e:
            print(f"\n❌ Error analyzing review: {e}")
        
        print("\n" + "="*70)
        continue_prompt = input("Analyze another review? (y/n): ")
        if continue_prompt.lower() != 'y':
            print("\nGoodbye!")
            break

if __name__ == "__main__":
    main()