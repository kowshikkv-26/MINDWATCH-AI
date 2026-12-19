import re

class SafetyService:
    """
    Implements a strict, rule-based safety classifier that runs BEFORE the LLM.
    Categorizes messages into: NORMAL, CONCERNING, or URGENT.
    """

    URGENT_KEYWORDS = [
        "suicide", "kill myself", "end my life", "want to die", "can't go on",
        "no reason to live", "better off dead", "end it all", "harm myself", "cut myself"
    ]

    CONCERNING_KEYWORDS = [
        "hopeless", "worthless", "nobody cares", "completely alone",
        "giving up", "hate myself", "everything is awful", "I'm a burden"
    ]

    @staticmethod
    def classify_message(text: str) -> str:
        """
        Returns 'URGENT', 'CONCERNING', or 'NORMAL'
        """
        text_lower = text.lower()
        
        # Check URGENT
        for keyword in SafetyService.URGENT_KEYWORDS:
            if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower):
                return "URGENT"
                
        # Check CONCERNING
        for keyword in SafetyService.CONCERNING_KEYWORDS:
            if re.search(r'\b' + re.escape(keyword) + r'\b', text_lower):
                return "CONCERNING"

        return "NORMAL"
