import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Optional, List

import requests

logger = logging.getLogger(__name__)


POSITIVE_WORDS = {
    'bullish', 'rally', 'surge', 'upgrade', 'buy', 'optimistic', 'gain', 'record',
    'strong', 'positive', 'beat', 'improve', 'growth', 'support'
}
NEGATIVE_WORDS = {
    'bearish', 'drop', 'dump', 'fear', 'selloff', 'lawsuit', 'ban', 'restrict',
    'crash', 'concern', 'negative', 'loss', 'fraud', 'hack', 'warning', 'default'
}


class NewsSentimentMonitor:
    def __init__(self, config):
        self.api_key = config.NEWSAPI_KEY
        self.enabled = config.NEWSAPI_ENABLED and bool(self.api_key)
        self.query = config.NEWSAPI_QUERY
        self.language = config.NEWSAPI_LANGUAGE
        self.refresh_minutes = max(1, config.NEWSAPI_REFRESH_MINUTES)
        self.max_articles = max(5, config.NEWSAPI_MAX_ARTICLES)
        self.negative_threshold = config.NEWSAPI_NEGATIVE_THRESHOLD
        self.positive_threshold = config.NEWSAPI_POSITIVE_THRESHOLD
        self.block_buys = config.NEWSAPI_BLOCK_BUYS

        self._cached_result: Optional[Dict] = None
        self._last_fetch: Optional[datetime] = None

    def get_latest_sentiment(self) -> Dict:
        if not self.enabled:
            return {'enabled': False}

        now = datetime.utcnow()
        if self._cached_result and self._last_fetch:
            if now - self._last_fetch < timedelta(minutes=self.refresh_minutes):
                return self._cached_result

        self._cached_result = self._fetch_and_score()
        self._last_fetch = now
        return self._cached_result

    def should_block_buy(self) -> (bool, Optional[str]):
        snapshot = self.get_latest_sentiment()
        if not snapshot.get('enabled'):
            return False, None
        score = snapshot.get('score', 0)
        if self.block_buys and score <= self.negative_threshold:
            reason = snapshot.get('top_headlines', [])
            summary = reason[0] if reason else snapshot.get('label', 'Negative news sentiment')
            return True, summary
        return False, None

    def _fetch_and_score(self) -> Dict:
        articles = self._fetch_articles()
        score, label = self._score_articles(articles)
        headlines = [self._format_headline(article) for article in articles][:5]

        return {
            'enabled': True,
            'score': score,
            'label': label,
            'headline_count': len(articles),
            'last_updated': datetime.utcnow().isoformat() + 'Z',
            'top_headlines': [h for h in headlines if h],
            'block_signal': score <= self.negative_threshold and self.block_buys,
        }

    def _fetch_articles(self) -> List[Dict]:
        url = 'https://newsapi.org/v2/everything'
        params = {
            'q': self.query,
            'language': self.language,
            'sortBy': 'publishedAt',
            'pageSize': self.max_articles,
            'apiKey': self.api_key
        }
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            payload = response.json()
            return payload.get('articles', [])
        except Exception as exc:
            logger.warning(f"News API fetch failed: {exc}")
            if self._cached_result:
                return []
            return []

    def _score_articles(self, articles: List[Dict]) -> (float, str):
        if not articles:
            return 0.0, 'Neutral'

        total_score = 0
        total_weight = 0

        for article in articles:
            text = ' '.join(
                filter(None, [article.get('title'), article.get('description'), article.get('content')])
            ).lower()
            words = text.split()
            pos = sum(1 for word in words if word in POSITIVE_WORDS)
            neg = sum(1 for word in words if word in NEGATIVE_WORDS)
            score = pos - neg
            total_score += score
            total_weight += 1

        normalized = total_score / total_weight if total_weight else 0.0
        normalized = max(min(normalized / 5.0, 1.0), -1.0)
        label = 'Positive' if normalized >= self.positive_threshold else 'Negative' if normalized <= self.negative_threshold else 'Neutral'
        return normalized, label

    def _format_headline(self, article: Dict) -> Optional[str]:
        title = article.get('title')
        source = article.get('source', {}).get('name')
        if not title:
            return None
        if source:
            return f"{title} ({source})"
        return title

