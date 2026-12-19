import re
from collections import Counter

class TopicService:
    """
    Topic Extraction Engine.
    Uses simple term frequency and normalization to extract primary topics from short journal entries.
    """

    STOPWORDS = set([
        "i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your", "yours",
        "yourself", "yourselves", "he", "him", "his", "himself", "she", "her", "hers",
        "herself", "it", "its", "itself", "they", "them", "their", "theirs", "themselves",
        "what", "which", "who", "whom", "this", "that", "these", "those", "am", "is", "are",
        "was", "were", "be", "been", "being", "have", "has", "had", "having", "do", "does",
        "did", "doing", "a", "an", "the", "and", "but", "if", "or", "because", "as", "until",
        "while", "of", "at", "by", "for", "with", "about", "against", "between", "into",
        "through", "during", "before", "after", "above", "below", "to", "from", "up", "down",
        "in", "out", "on", "off", "over", "under", "again", "further", "then", "once", "here",
        "there", "when", "where", "why", "how", "all", "any", "both", "each", "few", "more",
        "most", "other", "some", "such", "no", "nor", "not", "only", "own", "same", "so",
        "than", "too", "very", "s", "t", "can", "will", "just", "don", "should", "now",
        "really", "got", "get", "feel", "feeling", "day", "today", "tomorrow", "yesterday",
        "much", "too", "even", "like", "would", "could", "going", "make", "made", "know",
        "think", "thought", "things", "thing", "time", "around", "back", "still", "always"
    ])

    # Normalization mapping to group variations into a single root topic
    NORMALIZATION_MAP = {
        "exams": "exam",
        "examination": "exam",
        "examinations": "exam",
        "assignments": "assignment",
        "homeworks": "homework",
        "classes": "class",
        "friends": "friend",
        "parents": "parent",
        "kids": "child",
        "children": "child",
        "bosses": "boss",
        "coworker": "colleague",
        "coworkers": "colleague",
        "meetings": "meeting",
        "projects": "project",
        "deadlines": "deadline"
    }

    @staticmethod
    def extract_topics(text, max_topics=3):
        """
        Extracts up to max_topics from the text using normalized frequency.
        """
        # Clean text
        text_lower = text.lower()
        # Remove punctuation
        text_clean = re.sub(r'[^\w\s]', '', text_lower)
        
        words = text_clean.split()
        
        # Filter stopwords and short words
        filtered_words = [w for w in words if w not in TopicService.STOPWORDS and len(w) > 2]
        
        # Normalize
        normalized_words = [TopicService.NORMALIZATION_MAP.get(w, w) for w in filtered_words]
        
        # Count frequency
        word_counts = Counter(normalized_words)
        
        # Convert to score (normalized by max frequency)
        if not word_counts:
            return []
            
        max_freq = word_counts.most_common(1)[0][1]
        
        topics = []
        for word, count in word_counts.most_common(max_topics):
            # A simple score based on term frequency vs max frequency
            # (In a real TF-IDF, this would be weighed against corpus frequency)
            score = round(count / max_freq, 2)
            topics.append({
                "topic": word,
                "score": score
            })
            
        return topics
