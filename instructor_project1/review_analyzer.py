from pydantic import BaseModel, Field
from typing import List, Literal
from enum import Enum
import re

class SentimentScore(str, Enum):
    VERY_NEGATIVE = "very_negative"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    POSITIVE = "positive"
    VERY_POSITIVE = "very_positive"

class AspectSentiment(BaseModel):
    aspect: Literal["quality", "price", "shipping", "customer_service", "packaging"]
    sentiment: SentimentScore
    rating: int = Field(..., ge=1, le=5, description="Numerical rating 1-5")
    mentioned: bool = Field(..., description="Whether this aspect was mentioned in the review")
    quote: str | None = Field(None, description="Direct quote from review about this aspect")

class ProductFeature(BaseModel):
    feature: str = Field(..., description="Specific product feature mentioned")
    sentiment: SentimentScore
    importance: Literal["critical", "important", "minor"] = Field(..., description="How emphasized this feature was")

class ProsCons(BaseModel):
    pros: List[str] = Field(..., description="Positive aspects mentioned")
    cons: List[str] = Field(..., description="Negative aspects mentioned")

class ReviewAnalysis(BaseModel):
    overall_sentiment: SentimentScore
    overall_rating: int = Field(..., ge=1, le=5)
    aspect_sentiments: List[AspectSentiment]
    product_features: List[ProductFeature]
    pros_cons: ProsCons
    is_likely_fake: bool = Field(..., description="Whether review shows signs of being fake/spam")
    fake_indicators: List[str] = Field(default_factory=list, description="Reasons why review might be fake")
    reviewer_intent: Literal["genuine", "promotional", "complaint", "spam"] = Field(..., description="Primary intent of reviewer")
    helpful_score: int = Field(..., ge=1, le=10, description="How helpful is this review (1-10)")
    summary: str = Field(..., max_length=200, description="One-sentence summary of the review")

POSITIVE_WORDS = {
    "amazing", "excellent", "great", "perfect", "love", "best", "fantastic", 
    "wonderful", "awesome", "good", "nice", "happy", "satisfied", "recommend",
    "quality", "fast", "reliable", "worth", "comfortable", "easy"
}

NEGATIVE_WORDS = {
    "terrible", "awful", "bad", "worst", "hate", "disappointing", "poor",
    "broken", "defective", "cheap", "useless", "waste", "annoying", "slow",
    "difficult", "uncomfortable", "expensive", "overpriced", "drips", "mess"
}

ASPECT_KEYWORDS = {
    "quality": ["quality", "build", "material", "durability", "construction", "craftsmanship"],
    "price": ["price", "cost", "expensive", "cheap", "value", "worth", "affordable"],
    "shipping": ["shipping", "delivery", "arrived", "package", "received", "fast delivery"],
    "customer_service": ["customer service", "support", "responsive", "help", "assistance"],
    "packaging": ["packaging", "box", "wrapped", "packed", "container"]
}

FAKE_INDICATORS = {
    "excessive_punctuation": r"[!]{3,}",
    "all_caps": r"\b[A-Z]{4,}\b",
    "generic_praise": ["amazing", "best", "highly recommend", "5 stars"],
    "promotional": ["buy now", "click here", "limited time", "discount code"]
}

def count_sentiment_words(text: str) -> tuple[int, int]:
    """Count positive and negative words in text"""
    text_lower = text.lower()
    positive_count = sum(1 for word in POSITIVE_WORDS if word in text_lower)
    negative_count = sum(1 for word in NEGATIVE_WORDS if word in text_lower)
    return positive_count, negative_count

def determine_sentiment(positive: int, negative: int) -> SentimentScore:
    """Determine sentiment based on word counts"""
    diff = positive - negative
    if diff >= 3:
        return SentimentScore.VERY_POSITIVE
    elif diff >= 1:
        return SentimentScore.POSITIVE
    elif diff <= -3:
        return SentimentScore.VERY_NEGATIVE
    elif diff <= -1:
        return SentimentScore.NEGATIVE
    else:
        return SentimentScore.NEUTRAL

def extract_aspects(text: str) -> List[AspectSentiment]:
    """Extract aspect-specific sentiments"""
    text_lower = text.lower()
    aspects = []
    
    for aspect, keywords in ASPECT_KEYWORDS.items():
        mentioned = any(keyword in text_lower for keyword in keywords)
        
        if mentioned:
            aspect_text = ""
            for keyword in keywords:
                if keyword in text_lower:
                    start = text_lower.find(keyword)
                    aspect_text = text[max(0, start-30):min(len(text), start+50)]
                    break
            
            pos, neg = count_sentiment_words(aspect_text)
            sentiment = determine_sentiment(pos, neg)
            
            rating = 5 if sentiment == SentimentScore.VERY_POSITIVE else \
                    4 if sentiment == SentimentScore.POSITIVE else \
                    3 if sentiment == SentimentScore.NEUTRAL else \
                    2 if sentiment == SentimentScore.NEGATIVE else 1
            
            quote = aspect_text.strip()[:100] if aspect_text else None
            
            aspects.append(AspectSentiment(
                aspect=aspect,
                sentiment=sentiment,
                rating=rating,
                mentioned=True,
                quote=quote
            ))
        else:
            aspects.append(AspectSentiment(
                aspect=aspect,
                sentiment=SentimentScore.NEUTRAL,
                rating=3,
                mentioned=False,
                quote=None
            ))
    
    return aspects

def extract_features(text: str) -> List[ProductFeature]:
    """Extract product features mentioned"""
    features = []
    text_lower = text.lower()
    
    feature_keywords = {
        "brew quality": ["brew", "coffee", "flavor", "taste"],
        "auto-shutoff": ["auto-shutoff", "shutoff", "safety"],
        "carafe": ["carafe", "pot", "pouring"],
        "color": ["color", "appearance", "looks"],
        "fit": ["fit", "fits", "size"],
        "protection": ["protection", "protective", "reinforced"],
        "texture": ["texture", "feel", "grip", "slippery"]
    }
    
    for feature_name, keywords in feature_keywords.items():
        if any(keyword in text_lower for keyword in keywords):
            feature_text = ""
            for keyword in keywords:
                if keyword in text_lower:
                    start = text_lower.find(keyword)
                    feature_text = text[max(0, start-20):min(len(text), start+40)]
                    break
            
            pos, neg = count_sentiment_words(feature_text)
            sentiment = determine_sentiment(pos, neg)
            
            emphasis_words = ["very", "extremely", "really", "absolutely", "quite"]
            importance = "critical" if any(word in feature_text.lower() for word in emphasis_words) else \
                        "important" if abs(pos - neg) >= 2 else "minor"
            
            features.append(ProductFeature(
                feature=feature_name,
                sentiment=sentiment,
                importance=importance
            ))
    
    return features

def extract_pros_cons(text: str) -> ProsCons:
    """Extract pros and cons"""
    sentences = [s.strip() for s in text.split('.') if s.strip()]
    pros = []
    cons = []
    
    for sentence in sentences:
        pos, neg = count_sentiment_words(sentence)
        if pos > neg and len(sentence) > 20:
            pros.append(sentence)
        elif neg > pos and len(sentence) > 20:
            cons.append(sentence)
    
    return ProsCons(
        pros=pros[:5],
        cons=cons[:5]
    )

def detect_fake_review(text: str) -> tuple[bool, List[str]]:
    """Detect if review is likely fake"""
    indicators = []
    
    if re.search(FAKE_INDICATORS["excessive_punctuation"], text):
        indicators.append("Excessive punctuation (!!!) suggests promotional content")
    
    if len(re.findall(FAKE_INDICATORS["all_caps"], text)) >= 2:
        indicators.append("Multiple all-caps words indicate spam-like behavior")
    
    generic_count = sum(1 for phrase in FAKE_INDICATORS["generic_praise"] if phrase.lower() in text.lower())
    if generic_count >= 3:
        indicators.append("Generic praise without specific details")
    
    if any(phrase in text.lower() for phrase in FAKE_INDICATORS["promotional"]):
        indicators.append("Contains promotional language")
    
    if len(text.split()) < 15:
        indicators.append("Very short review with minimal detail")
    
    is_fake = len(indicators) >= 2
    
    return is_fake, indicators

def determine_intent(text: str, is_fake: bool) -> str:
    """Determine reviewer's intent"""
    if is_fake:
        return "spam"
    
    pos, neg = count_sentiment_words(text)
    
    if "!!!" in text or re.search(r"recommend|best|amazing", text, re.I):
        return "promotional"
    elif neg >= pos + 2:
        return "complaint"
    else:
        return "genuine"

def calculate_helpfulness(text: str, features: List[ProductFeature], pros: List[str], cons: List[str]) -> int:
    """Calculate how helpful the review is"""
    score = 5
    
    if len(text.split()) > 50:
        score += 2
    elif len(text.split()) > 100:
        score += 3
    
    score += min(len(features), 2)
    
    if pros and cons:
        score += 2
    
    score = min(score, 10)
    score = max(score, 1)
    
    return score

def analyze_review(review_text: str) -> ReviewAnalysis:
    """Analyze a product review and extract structured insights using mock AI"""
    
    positive_count, negative_count = count_sentiment_words(review_text)
    overall_sentiment = determine_sentiment(positive_count, negative_count)
    
    overall_rating = 5 if overall_sentiment == SentimentScore.VERY_POSITIVE else \
                    4 if overall_sentiment == SentimentScore.POSITIVE else \
                    3 if overall_sentiment == SentimentScore.NEUTRAL else \
                    2 if overall_sentiment == SentimentScore.NEGATIVE else 1
    
    aspect_sentiments = extract_aspects(review_text)
    product_features = extract_features(review_text)
    pros_cons = extract_pros_cons(review_text)
    is_fake, fake_indicators = detect_fake_review(review_text)
    reviewer_intent = determine_intent(review_text, is_fake)
    helpful_score = calculate_helpfulness(review_text, product_features, pros_cons.pros, pros_cons.cons)
    
    summary = review_text.split('.')[0][:150] if review_text else "No summary available"
    
    return ReviewAnalysis(
        overall_sentiment=overall_sentiment,
        overall_rating=overall_rating,
        aspect_sentiments=aspect_sentiments,
        product_features=product_features,
        pros_cons=pros_cons,
        is_likely_fake=is_fake,
        fake_indicators=fake_indicators,
        reviewer_intent=reviewer_intent,
        helpful_score=helpful_score,
        summary=summary
    )

def print_analysis(review: str, analysis: ReviewAnalysis):
    """Pretty print the analysis results"""
    
    print("\n" + "="*70)
    print("REVIEW TEXT:")
    print("="*70)
    print(review)
    print("\n" + "="*70)
    print("ANALYSIS RESULTS:")
    print("="*70)
    
    print(f"\n📊 Overall Sentiment: {analysis.overall_sentiment.value.replace('_', ' ').title()}")
    print(f"⭐ Overall Rating: {analysis.overall_rating}/5")
    print(f"💡 Summary: {analysis.summary}")
    print(f"🎯 Reviewer Intent: {analysis.reviewer_intent.title()}")
    print(f"👍 Helpfulness Score: {analysis.helpful_score}/10")
    
    print("\n📋 Aspect-Specific Sentiments:")
    for aspect in analysis.aspect_sentiments:
        if aspect.mentioned:
            emoji = "✅" if "positive" in aspect.sentiment.value else "❌" if "negative" in aspect.sentiment.value else "➖"
            print(f"   {emoji} {aspect.aspect.replace('_', ' ').title()}: {aspect.sentiment.value.replace('_', ' ').title()} ({aspect.rating}/5)")
            if aspect.quote:
                print(f"      Quote: \"{aspect.quote}\"")
    
    print("\n🔍 Product Features Mentioned:")
    for feature in analysis.product_features:
        emoji = "✅" if "positive" in feature.sentiment.value else "❌" if "negative" in feature.sentiment.value else "➖"
        importance_emoji = "🔥" if feature.importance == "critical" else "⚡" if feature.importance == "important" else "•"
        print(f"   {emoji} {importance_emoji} {feature.feature} ({feature.sentiment.value.replace('_', ' ').title()})")
    
    print("\n✅ Pros:")
    for pro in analysis.pros_cons.pros:
        print(f"   + {pro}")
    
    print("\n❌ Cons:")
    for con in analysis.pros_cons.cons:
        print(f"   - {con}")
    
    if analysis.is_likely_fake:
        print("\n⚠️  WARNING: Possible Fake/Spam Review")
        print("   Indicators:")
        for indicator in analysis.fake_indicators:
            print(f"   • {indicator}")
    else:
        print("\n✅ Review appears genuine")

def main():
    sample_reviews = [
        """This laptop is absolutely amazing!!! Best purchase ever!!! 
        Fast shipping, great quality, highly recommend to everyone!!! 
        5 stars all the way!!!""",
        
        """I bought this coffee maker 3 months ago and have mixed feelings. 
        The brew quality is excellent - makes rich, flavorful coffee comparable to my local café. 
        However, the carafe drips when pouring, making a mess on my counter every morning. 
        Also, the price feels a bit high for what you get. Customer service was responsive when 
        I asked about the dripping issue, but they just said it's "normal". The auto-shutoff 
        feature is great for safety. Overall, good coffee but annoying design flaws.""",
        
        """Received this phone case yesterday. The color is nice and it fits my iPhone perfectly. 
        Protection seems decent with reinforced corners. Shipping took 2 weeks though, which was 
        longer than expected. Price was reasonable compared to Apple's official cases. 
        The texture is a bit slippery so I might add a pop socket. No complaints so far."""
    ]
    
    print("\n🔍 PRODUCT REVIEW SENTIMENT ANALYZER")
    print("Using rule-based analysis (no AI required)...\n")
    
    for i, review in enumerate(sample_reviews, 1):
        print(f"\n{'='*70}")
        print(f"REVIEW #{i}")
        print(f"{'='*70}")
        
        analysis = analyze_review(review)
        print_analysis(review, analysis)
        
        print("\n" + "="*70)
    
    print("\n✅ Analysis complete! All reviews processed.\n")

if __name__ == "__main__":
    main()