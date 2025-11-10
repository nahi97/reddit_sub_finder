# Reddit Subreddit Finder

A Python script that automatically searches Reddit for subreddits relevant to your topic and filters them based on their posting rules.  
Designed to help you find subreddits that allow link sharing, content promotion, or discussion within specific themes (e.g., tech startups, data science, AI, healthcare, etc.).

---

## 🚀 Features

- Uses the **Reddit API** via `praw`
- Searches for subreddits by keyword
- Retrieves each subreddit's rules and subscriber count
- Filters subreddits based on posting rules (e.g., allows links, promotions, or discussions)
- Exports results to a CSV file for easy review
- Secure credential handling via `.env` file

---

## 🛠️ Installation

1. **Clone this repository:**

   ```bash
   git clone https://github.com/nahi97/reddit_sub_finder.git
   cd reddit_sub_finder
