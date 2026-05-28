import re
import jieba
import jieba.analyse
from typing import List, Dict, Any, Tuple
from collections import Counter
from urllib.parse import urlparse


class ContentAnalyzer:
    URL_PATTERN = re.compile(
        r'https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+'
        r'(?:/[^\s<>"]*)?'
    )
    EMAIL_PATTERN = re.compile(
        r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    )
    PHONE_PATTERN = re.compile(
        r'1[3-9]\d{9}'
    )
    ATTACHMENT_PATTERNS = [
        (r'附件[：:]\s*([^\n，。；]+)', 'attachment'),
        (r'详见[：:]\s*([^\n，。；]+)', 'reference'),
        (r'参见[：:]\s*([^\n，。；]+)', 'reference'),
        (r'([\w\-]+\.(?:docx?|xlsx?|pdf|txt|ppt|pptx|zip|rar|7z))', 'file'),
    ]
    INTERNAL_LINK_PATTERNS = [
        (r'第[一二三四五六七八九十百千\d]+章', 'chapter'),
        (r'第[一二三四五六七八九十百千\d]+节', 'section'),
        (r'第[一二三四五六七八九十百千\d]+条', 'article'),
        (r'第[一二三四五六七八九十百千\d]+款', 'paragraph'),
        (r'见图[：:\s]*[\d\-]+', 'figure'),
        (r'见表[：:\s]*[\d\-]+', 'table'),
    ]

    @classmethod
    def extract_links(cls, content: str) -> List[Dict[str, Any]]:
        links = []
        seen = set()

        for match in cls.URL_PATTERN.finditer(content):
            url = match.group()
            if url not in seen:
                seen.add(url)
                parsed = urlparse(url)
                link_type = 'external'
                if parsed.netloc and ('localhost' in parsed.netloc or '192.168' in parsed.netloc or '10.' in parsed.netloc):
                    link_type = 'internal'
                links.append({
                    'link_type': link_type,
                    'link_url': url,
                    'link_text': cls._get_link_text(content, match.start(), match.end()),
                    'position': match.start()
                })

        for match in cls.EMAIL_PATTERN.finditer(content):
            email = match.group()
            if email not in seen:
                seen.add(email)
                links.append({
                    'link_type': 'email',
                    'link_url': f'mailto:{email}',
                    'link_text': email,
                    'position': match.start()
                })

        for match in cls.PHONE_PATTERN.finditer(content):
            phone = match.group()
            if phone not in seen:
                seen.add(phone)
                links.append({
                    'link_type': 'phone',
                    'link_url': f'tel:{phone}',
                    'link_text': phone,
                    'position': match.start()
                })

        for pattern, link_type in cls.INTERNAL_LINK_PATTERNS:
            for match in re.finditer(pattern, content):
                text = match.group()
                if text not in seen:
                    seen.add(text)
                    links.append({
                        'link_type': f'internal_{link_type}',
                        'link_url': text,
                        'link_text': text,
                        'position': match.start()
                    })

        return links

    @classmethod
    def _get_link_text(cls, content: str, start: int, end: int) -> str:
        window_start = max(0, start - 20)
        window_end = min(len(content), end + 20)
        context = content[window_start:window_end]
        clean_text = re.sub(r'https?://\S+', '', context).strip()
        clean_text = clean_text.replace('\n', ' ').strip()
        if clean_text:
            return clean_text[:50]
        return content[start:end][:50]

    @classmethod
    def extract_attachments(cls, content: str) -> List[Dict[str, Any]]:
        attachments = []
        seen = set()

        for pattern, att_type in cls.ATTACHMENT_PATTERNS:
            for match in re.finditer(pattern, content):
                filename = match.group(1) if att_type != 'file' else match.group()
                filename = filename.strip()
                if filename and filename not in seen:
                    seen.add(filename)
                    file_ext = filename.split('.')[-1].lower() if '.' in filename else ''
                    attachments.append({
                        'filename': filename,
                        'file_type': cls._get_file_type(file_ext, att_type),
                        'description': cls._get_attachment_context(content, match.start()),
                    })

        return attachments

    @classmethod
    def _get_file_type(cls, ext: str, att_type: str) -> str:
        type_map = {
            'doc': 'Word文档',
            'docx': 'Word文档',
            'xls': 'Excel文档',
            'xlsx': 'Excel文档',
            'pdf': 'PDF文档',
            'txt': '文本文件',
            'ppt': 'PPT文档',
            'pptx': 'PPT文档',
            'zip': '压缩文件',
            'rar': '压缩文件',
            '7z': '压缩文件',
        }
        return type_map.get(ext, att_type)

    @classmethod
    def _get_attachment_context(cls, content: str, position: int) -> str:
        start = max(0, position - 30)
        end = min(len(content), position + 50)
        context = content[start:end]
        context = context.replace('\n', ' ').strip()
        return context[:100] + '...' if len(context) > 100 else context

    @classmethod
    def generate_summary(cls, title: str, content: str, max_length: int = 200, style: str = 'balanced') -> str:
        if not content.strip():
            return title

        sentences = re.split(r'[。！？.!?\n]', content)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return title[:max_length]

        if len(sentences) <= 3:
            summary = '。'.join(sentences)
            return summary[:max_length] + '...' if len(summary) > max_length else summary

        full_text = title + ' ' + content

        if style == 'title':
            return cls._generate_title_style_summary(sentences, full_text, max_length)
        elif style == 'detailed':
            return cls._generate_detailed_summary(sentences, full_text, max_length)
        else:
            return cls._generate_balanced_summary(sentences, full_text, max_length)

    @classmethod
    def _generate_title_style_summary(cls, sentences: List[str], full_text: str, max_length: int) -> str:
        keywords = jieba.analyse.extract_tags(full_text, topK=15, withWeight=True)
        keyword_weights = {k: v for k, v in keywords}

        sentence_scores = []
        for i, sentence in enumerate(sentences[:10]):
            score = 0.0
            words = jieba.lcut(sentence)
            for word in words:
                if word in keyword_weights:
                    score += keyword_weights[word]

            position_weight = 2.0 if i == 0 else 1.2 if i == 1 else 0.8 if i == 2 else 0.5
            score *= position_weight

            if 15 < len(sentence) < 60:
                score *= 1.3
            elif len(sentence) < 10 or len(sentence) > 100:
                score *= 0.7

            sentence_scores.append((score, i, sentence))

        sentence_scores.sort(key=lambda x: x[0], reverse=True)
        top_sentence = sentence_scores[0][2]

        if len(top_sentence) > max_length:
            top_sentence = top_sentence[:max_length-3] + '...'

        return top_sentence

    @classmethod
    def _generate_detailed_summary(cls, sentences: List[str], full_text: str, max_length: int) -> str:
        keywords = jieba.analyse.extract_tags(full_text, topK=20, withWeight=True)
        keyword_weights = {k: v for k, v in keywords}

        sentence_scores = []
        for i, sentence in enumerate(sentences[:15]):
            score = 0.0
            words = jieba.lcut(sentence)
            for word in words:
                if word in keyword_weights:
                    score += keyword_weights[word]

            position_weight = 1.5 if i == 0 else 1.2 if i == 1 else 1.0 if i < 5 else 0.7
            score *= position_weight

            sentence_scores.append((score, i, sentence))

        sentence_scores.sort(key=lambda x: x[0], reverse=True)
        top_sentences = sentence_scores[:5]
        top_sentences.sort(key=lambda x: x[1])

        summary_parts = []
        current_length = 0
        for _, _, sentence in top_sentences:
            if current_length + len(sentence) + 2 <= max_length:
                summary_parts.append(sentence)
                current_length += len(sentence) + 2
            else:
                remaining = max_length - current_length
                if remaining > 10:
                    summary_parts.append(sentence[:remaining-3] + '...')
                break

        summary = '。'.join(summary_parts)
        if not summary.endswith('...') and len(summary) < max_length - 3:
            pass
        return summary

    @classmethod
    def _generate_balanced_summary(cls, sentences: List[str], full_text: str, max_length: int) -> str:
        keywords = jieba.analyse.extract_tags(full_text, topK=20, withWeight=True)
        keyword_weights = {k: v for k, v in keywords}

        sentence_scores = []
        for i, sentence in enumerate(sentences[:12]):
            score = 0.0
            words = jieba.lcut(sentence)
            for word in words:
                if word in keyword_weights:
                    score += keyword_weights[word]

            position_weight = 1.8 if i == 0 else 1.3 if i == 1 else 1.0 if i < 5 else 0.8
            score *= position_weight

            if 20 < len(sentence) < 80:
                score *= 1.2
            elif len(sentence) < 10 or len(sentence) > 120:
                score *= 0.8

            sentence_scores.append((score, i, sentence))

        sentence_scores.sort(key=lambda x: x[0], reverse=True)
        top_sentences = sentence_scores[:3]
        top_sentences.sort(key=lambda x: x[1])

        summary = '。'.join([s[2] for s in top_sentences])
        if len(summary) > max_length:
            summary = summary[:max_length-3] + '...'

        return summary

    @classmethod
    def generate_structured_summary(cls, title: str, content: str) -> Dict[str, Any]:
        sentences = re.split(r'[。！？.!?\n]', content)
        sentences = [s.strip() for s in sentences if s.strip()]

        full_text = title + ' ' + content
        keywords = jieba.analyse.extract_tags(full_text, topK=10, withWeight=False)

        short_summary = cls.generate_summary(title, content, max_length=100, style='title')
        medium_summary = cls.generate_summary(title, content, max_length=200, style='balanced')
        long_summary = cls.generate_summary(title, content, max_length=400, style='detailed')

        topics = cls._extract_topics(content, keywords)

        return {
            'short': short_summary,
            'medium': medium_summary,
            'long': long_summary,
            'keywords': keywords,
            'topics': topics,
            'sentence_count': len(sentences),
            'word_count': len(jieba.lcut(content))
        }

    @classmethod
    def _extract_topics(cls, content: str, keywords: List[str]) -> List[str]:
        topic_sentences = []
        sentences = re.split(r'[。！？.!?\n]', content)

        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            kw_count = sum(1 for kw in keywords if kw in sentence)
            if kw_count >= 2 and len(sentence) < 100:
                topic_sentences.append(sentence)

        return topic_sentences[:5]
