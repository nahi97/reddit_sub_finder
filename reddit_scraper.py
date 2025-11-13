"""
find_survey_friendly_subs.py
--------------------------------
Enhanced version that finds subreddits allowing academic survey recruitment
without moderator approval, with improved classification and error handling.

Usage:
    python find_survey_friendly_subs.py
"""
import re
import configparser
import praw
import pandas as pd
import sys


print("🚀 Script starting...")

# Load credentials from auth.ini
try:
    print("📁 Loading configuration...")
    config = configparser.ConfigParser()
    config.read("auth.ini")

    CLIENT_ID = config["reddit"]["CLIENT_ID"]
    CLIENT_SECRET = config["reddit"]["CLIENT_SECRET"]
    USER_AGENT = config["reddit"]["USER_AGENT"]
    USERNAME = config["reddit"].get("USERNAME")
    PASSWORD = config["reddit"].get("PASSWORD")
    
    print(f"✅ Config loaded successfully")
    print(f"   CLIENT_ID: {CLIENT_ID[:10]}...")
    print(f"   USER_AGENT: {USER_AGENT}")
    
except Exception as e:
    print(f"❌ Failed to load config: {e}")
    sys.exit(1)


# Enhanced search terms
SEARCH_TERMS = [
    # Core terms
    "survey", "academic", "research", "psychology", "AI", "ethics",
    # Additional broad terms
    "science", "study", "experiment", "opinion", "questionnaire", 
    "university", "student", "education", "philosophy", "technology",
    # Specific to moral machine research
    "moral", "decision", "autonomous", "behavior", "sociology"
]

MIN_SUBSCRIBERS = 5000

print(f"🔍 Search terms: {SEARCH_TERMS}")
print(f"📊 Min subscribers: {MIN_SUBSCRIBERS:,}")

# 🚫 Forbidden patterns (surveys explicitly banned)
FORBIDDEN_PATTERNS = [
    # Original patterns
    r"no\s+surveys?",
    r"no\s+(external\s+)?links?",
    r"self[- ]?promotion\s+(is\s+)?not\s+allowed",
    r"no\s+advertis(ing|ement)s?",
    r"no\s+recruit(ment|ing)",
    r"research\s+(recruitment|requests)\s+not\s+allowed",
    r"surveys?\s+(will\s+be\s+)?removed",
    r"discussion\s+only",
    r"native\s+polls\s+only",
    r"no\s+spam",
    r"no\s+solicitation",
    r"posts\s+will\s+be\s+removed",
    # Team feedback additions
    r"surveys?\s+go\s+only\s+in\s+(the\s+)?weekly\s+thread",
    r"contact\s+mods?\s+before\s+posting\s+surveys?",
    r"no\s+(google\s+form|qualtrics)\s+links?",
    r"no\s+market\s+research",
    r"survey\s+posts?\s+auto[- ]?removed",
    r"text[- ]?only",
    r"survey\s+links?\s+banned",
    r"participant\s+recruitment\s+not\s+allowed",
    # Proximity-based patterns (survey/study near banned words)
    r"(survey|study|questionnaire).{0,20}(removed|banned|not\s+allowed|prohibited)",
    r"(removed|banned|not\s+allowed|prohibited).{0,20}(survey|study|questionnaire)",
]

# ✅ Strong positive indicators (explicitly welcoming)
ALLOWED_PATTERNS = [
    # Original patterns
    r"survey\s+exchange",
    r"take\s+my\s+survey",
    r"academic\s+(study|research)",
    r"research\s+participation",
    r"help\s+(me\s+)?with\s+my\s+survey",
    r"student\s+(survey|research)",
    r"questionnaire\s+(participation|allowed)",
    r"survey\s+(welcome|allowed|encouraged)",
    r"research\s+(welcome|allowed|encouraged)",
    r"academic\s+(surveys?|research)\s+(ok|allowed|welcome)",
    r"feel\s+free\s+to\s+(post|share)\s+(surveys?|research)",
    # Team feedback additions
    r"survey\s+flair\s+available",
    r"survey\s+megathread",
    r"post\s+your\s+study",
    r"participants?\s+wanted",
    r"(student|grad|phd)\s+surveys?\s+allowed",
    r"irb[- ]?approved\s+study\s+welcome",
    r"weekly\s+survey\s+post",
    r"(qualtrics|typeform)\s+allowed",
    # Proximity-based patterns (survey/study near positive words)
    r"(survey|study|questionnaire).{0,20}(allowed|welcome|encouraged|permitted)",
    r"(allowed|welcome|encouraged|permitted).{0,20}(survey|study|questionnaire)",
]

# 🟡 Positive indicators (likely welcoming but not explicit)
POSITIVE_INDICATORS = [
    # Original patterns
    r"community\s+(discussion|research)",
    r"open\s+discussion",
    r"share\s+your\s+(thoughts|experience|opinion)",
    r"what\s+do\s+you\s+think",
    r"tell\s+us\s+about",
    r"interested\s+in\s+hearing",
    r"academic\s+community",
    r"research\s+community",
    r"student\s+(community|discussion)",
    r"university\s+(research|discussion)",
    r"thesis\s+help",
    r"dissertation\s+help",
    r"study\s+(help|discussion)",
    r"participate\s+in\s+(research|studies?)",
    r"looking\s+for\s+participants",
    r"volunteers?\s+(needed|wanted)",
    r"data\s+collection",
    r"graduate\s+(student|research)",
    r"phd\s+(student|research)",
    # Team feedback additions
    r"help\s+my\s+thesis",
    r"dissertation\s+participants?",
    r"graduate\s+research",
    r"participant\s+call",
    r"survey\s+request",
    r"study\s+recruitment",
    r"looking\s+for\s+(respondents?|volunteers?)",
    r"research\s+participation\s+thread",
    r"mod[- ]?approved\s+survey",
]

# 🔄 Conditional patterns (require follow-up action)
CONDITIONAL_PATTERNS = [
    r"surveys?\s+allowed\s+with\s+mod\s+approval",
    r"post\s+only\s+in\s+weekly\s+survey\s+thread",
    r"contact\s+moderators?\s+first",
    r"surveys?\s+permitted\s+with\s+permission",
    r"mod\s+approval\s+required",
]

# 🎯 Topic relevance keywords
TOPIC_KEYWORDS = [
    "ai", "artificial", "intelligence", "ethics", "philosophy", "psychology", 
    "behavior", "behaviour", "moral", "decision", "autonomous", "trolley",
    "dilemma", "research", "academic", "study", "science"
]

# 🎯 Specific high-value subreddits to check directly
SPECIFIC_TARGETS = [
    "samplesize", "surveyexchange", "takemysurvey", "surveyshare",
    "college", "university", "gradschool", "PhD", "academia", "askacademia",
    "psychology", "askpsychology", "academicpsychology", "psychologystudents",
    "philosophy", "askphilosophy", "ethics", "artificial", "ChatGPT",
    "technology", "futurology", "science", "askscience",
    "askreddit", "nostupidquestions", "tooafraidtoask", "casualconversation",
    "changemyview", "socialskills", "relationships", "advice"
]


def enhanced_classification(text: str):
    """Enhanced classification with more nuanced categories including conditional approval."""
    text = text.lower()
    
    if any(re.search(p, text) for p in FORBIDDEN_PATTERNS):
        return "Forbidden"
    if any(re.search(p, text) for p in ALLOWED_PATTERNS):
        return "Allowed"
    if any(re.search(p, text) for p in CONDITIONAL_PATTERNS):
        return "Conditional_Approval"
    if any(re.search(p, text) for p in POSITIVE_INDICATORS):
        return "Likely_Allowed"
    return "Neutral"


def topic_relevant(text: str):
    """Check if subreddit is conceptually relevant to our research."""
    text = text.lower()
    return any(k in text for k in TOPIC_KEYWORDS)


def get_min_subscribers(status):
    """Different thresholds based on how survey-friendly they are."""
    if status == "Allowed":
        return 1000    # Lower bar for explicitly welcoming subs
    elif status in ["Likely_Allowed", "Conditional_Approval"]:
        return 2500    # Medium bar for potentially friendly
    else:
        return MIN_SUBSCRIBERS   # Keep high bar for neutral/unknown


def process_subreddit(sub, source="search"):
    """Process a single subreddit and return result dict or None."""
    try:
        # Check if subscriber count is available
        if sub.subscribers is None:
            print(f"     ⏩ Skipped (subscriber count unavailable)")
            return None
            
        # Check basic properties first
        if sub.over18:
            print(f"     ⏩ Skipped (NSFW)")
            return None
            
        if hasattr(sub, 'subreddit_type') and sub.subreddit_type == "restricted":
            print(f"     ⏩ Skipped (restricted)")
            return None
        
        # Get subreddit information
        subrules = []
        try:
            for rule in sub.rules:  # Fixed: removed parentheses
                if hasattr(rule, 'short_name') and hasattr(rule, 'description'):
                    subrules.append(f"{rule.short_name}: {rule.description}")
            print(f"     📋 Got {len(subrules)} rules")
        except Exception as rule_error:
            print(f"     ⚠️ Couldn't get rules: {rule_error}")
        
        # Combine all text for analysis
        description = getattr(sub, 'public_description', '') or ''
        title = getattr(sub, 'title', '') or ''
        text = f"{sub.display_name} {title} {description} {' '.join(subrules)}"
        
        # Classify the subreddit
        status = enhanced_classification(text)
        relevant = topic_relevant(text)
        
        # Apply dynamic subscriber threshold
        min_subs = get_min_subscribers(status)
        if sub.subscribers < min_subs:
            print(f"     ⏩ Skipped (too few subscribers: {sub.subscribers:,} < {min_subs:,})")
            return None
        
        result = {
            "name": sub.display_name,
            "title": title,
            "subscribers": sub.subscribers,
            "status": status,
            "relevant": relevant,
            "url": f"https://www.reddit.com/r/{sub.display_name}",
            "source": source,
            "description": description[:200] + "..." if len(description) > 200 else description
        }
        
        print(f"     ✅ Added: {status} | Relevant: {relevant} | {sub.subscribers:,} subs")
        return result
        
    except Exception as e:
        print(f"     ❌ Error processing {sub.display_name}: {e}")
        return None


def check_specific_subreddits(reddit_instance):
    """Check specific target subreddits directly."""
    print(f"\n🎯 Checking {len(SPECIFIC_TARGETS)} specific target subreddits...")
    results = []
    
    for i, sub_name in enumerate(SPECIFIC_TARGETS):
        print(f"   [{i+1}/{len(SPECIFIC_TARGETS)}] Checking r/{sub_name}...")
        try:
            sub = reddit_instance.subreddit(sub_name)
            # Force load to check if it exists
            _ = sub.display_name
            
            result = process_subreddit(sub, source="targeted")
            if result:
                results.append(result)
                
        except Exception as e:
            print(f"     ❌ Failed to access r/{sub_name}: {e}")
    
    return results


def main():
    """Run the enhanced subreddit search and filtering."""
    print("\n🔍 Starting main function...")
    print("🌐 Connecting to Reddit API...")

    # Use read-only mode
    try:
        reddit_instance = praw.Reddit(
            client_id=CLIENT_ID,
            client_secret=CLIENT_SECRET,
            user_agent=USER_AGENT,
        )
        print("✅ Reddit instance created")
    except Exception as e:
        print(f"❌ Failed to create Reddit instance: {e}")
        return

    # Test connection first
    try:
        print("🧪 Testing connection...")
        test_sub = reddit_instance.subreddit("python")
        subscribers = test_sub.subscribers
        print(f"✅ Connected successfully! r/python has {subscribers:,} subscribers")
    except Exception as e:
        print(f"❌ Connection test failed: {e}")
        print(f"Error type: {type(e).__name__}")
        return

    results = []
    total_processed = 0

    # Search by terms
    for i, term in enumerate(SEARCH_TERMS):
        print(f"\n🔎 [{i+1}/{len(SEARCH_TERMS)}] Searching subreddits related to '{term}'...")
        
        try:
            search_results = list(reddit_instance.subreddits.search(term, limit=25))
            print(f"   Found {len(search_results)} subreddits for '{term}'")
            
            for j, sub in enumerate(search_results):
                total_processed += 1
                print(f"   [{j+1}/{len(search_results)}] Processing r/{sub.display_name}...")
                
                result = process_subreddit(sub, source=f"search:{term}")
                if result:
                    results.append(result)
                    
        except Exception as e:
            print(f"❌ Search for '{term}' failed: {e}")
            print(f"Error type: {type(e).__name__}")

    # Check specific targets
    specific_results = check_specific_subreddits(reddit_instance)
    results.extend(specific_results)

    print(f"\n📊 Processing complete!")
    print(f"   Total subreddits processed: {total_processed}")
    print(f"   Specific targets checked: {len(SPECIFIC_TARGETS)}")
    print(f"   Total results collected: {len(results)}")

    if not results:
        print("\n⚠️ No results found. Check your criteria or search terms.")
        return

    # Create DataFrame and remove duplicates
    try:
        print("\n💾 Creating and saving results...")
        df = pd.DataFrame(results)
        
        # Remove duplicates based on subreddit name
        print(f"   Removing duplicates...")
        original_count = len(df)
        df = df.drop_duplicates(subset=['name'], keep='first')
        duplicates_removed = original_count - len(df)
        print(f"   Removed {duplicates_removed} duplicates")
        
        # Sort by priority: status, relevance, subscribers
        df = df.sort_values(
            by=["status", "relevant", "subscribers"], 
            ascending=[True, False, False]
        )

        output_file = "survey_friendly_subs.csv"
        df.to_csv(output_file, index=False)

        print(f"✅ Results saved to: {output_file}")
        
        # Enhanced breakdown
        print(f"\n📊 Breakdown by status:")
        status_counts = df['status'].value_counts()
        for status, count in status_counts.items():
            print(f"   {status}: {count}")
        
        print(f"\n🎯 Relevance breakdown:")
        relevance_counts = df['relevant'].value_counts()
        for relevant, count in relevance_counts.items():
            print(f"   {'Relevant' if relevant else 'Not Relevant'}: {count}")
        
        # Show top results by category
        print(f"\n🟢 ALLOWED subreddits:")
        allowed = df[df['status'] == 'Allowed'].head(5)
        if len(allowed) > 0:
            for _, row in allowed.iterrows():
                print(f"  • r/{row['name']} ({row['subscribers']:,} subs) {'🎯' if row['relevant'] else ''}")
        else:
            print("   None found")
        
        print(f"\n🔄 CONDITIONAL_APPROVAL subreddits (contact mods first):")
        conditional = df[df['status'] == 'Conditional_Approval'].head(10)
        if len(conditional) > 0:
            for _, row in conditional.iterrows():
                print(f"  • r/{row['name']} ({row['subscribers']:,} subs) {'🎯' if row['relevant'] else ''} - CONTACT MODS")
        else:
            print("   None found")
        
        print(f"\n🟡 LIKELY_ALLOWED subreddits:")
        likely = df[df['status'] == 'Likely_Allowed'].head(10)
        if len(likely) > 0:
            for _, row in likely.iterrows():
                print(f"  • r/{row['name']} ({row['subscribers']:,} subs) {'🎯' if row['relevant'] else ''}")
        else:
            print("   None found")
            
        print(f"\n📋 Top 10 NEUTRAL (high-value targets for manual review):")
        neutral_relevant = df[(df['status'] == 'Neutral') & (df['relevant'] == True)].head(10)
        if len(neutral_relevant) > 0:
            for _, row in neutral_relevant.iterrows():
                print(f"  • r/{row['name']} ({row['subscribers']:,} subs) 🎯 - MANUAL REVIEW NEEDED")
        else:
            # Show top neutral by subscriber count if no relevant ones
            neutral_top = df[df['status'] == 'Neutral'].head(5)
            for _, row in neutral_top.iterrows():
                print(f"  • r/{row['name']} ({row['subscribers']:,} subs) {'🎯' if row['relevant'] else ''}")
            
    except Exception as e:
        print(f"❌ Failed to save results: {e}")

    # Final summary
    print(f"\n📈 SUMMARY:")
    print(f"   🟢 Confirmed good: {len(df[df['status'] == 'Allowed'])}")
    print(f"   🔄 Conditional (contact mods): {len(df[df['status'] == 'Conditional_Approval'])}")
    print(f"   🟡 Likely good: {len(df[df['status'] == 'Likely_Allowed'])}")
    print(f"   📋 Need manual review: {len(df[df['status'] == 'Neutral'])}")
    print(f"   🔴 Forbidden: {len(df[df['status'] == 'Forbidden'])}")
    print(f"   🎯 Topic-relevant: {len(df[df['relevant'] == True])}")


if __name__ == "__main__":
    try:
        main()
        print("\n🎉 Script completed successfully!")
        print("\n💡 NEXT STEPS:")
        print("   1. Review 'Allowed' subreddits - start posting there!")
        print("   2. Contact moderators for 'Conditional_Approval' subreddits")
        print("   3. Manually check 'Likely_Allowed' subreddit rules")
        print("   4. Check rules for top 'Neutral' subreddits marked as relevant")
        print("   5. Consider reaching out to moderators for promising communities")
        
    except KeyboardInterrupt:
        print("\n⏹️ Script interrupted by user")
    except Exception as e:
        print(f"\n💥 Unexpected error: {e}")
        import traceback
        traceback.print_exc()
