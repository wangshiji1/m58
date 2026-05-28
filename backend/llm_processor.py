import json
import re
import httpx
import jieba
import jieba.analyse
from typing import List, Dict, Any, Optional, Tuple
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
import numpy as np
from config import LLM_API_URL, LLM_API_KEY, LLM_MODEL, CATEGORIES


class LLMProcessor:
    def __init__(self, db_session=None):
        self.api_url = LLM_API_URL
        self.api_key = LLM_API_KEY
        self.model = LLM_MODEL
        self.use_llm = bool(self.api_key)
        self.db_session = db_session
        self.category_keywords = self._init_category_keywords()
        self.custom_tag_words = set()
        self._init_jieba()
        self._load_custom_rules()

    def _init_jieba(self):
        domain_words = [
            '微服务', '容器化', 'DevOps', 'CI/CD', 'Kubernetes', 'Docker',
            'API网关', '负载均衡', '熔断降级', '服务发现', '配置中心',
            '技术架构', '系统架构', '数据架构', '应用架构', '业务架构',
            '产品需求', '用户故事', '验收标准', '迭代计划', ' sprint backlog',
            '财务分析', '资产负债', '现金流量', '利润分配', '成本核算',
            '绩效考核', '薪酬福利', '培训发展', '招聘配置', '员工关系',
            '项目管理', '风险管理', '质量管理', '范围管理', '时间管理',
            '市场调研', '竞品分析', '用户画像', '营销策略', '品牌推广',
            '客户关系', '合同管理', '需求对接', '售后服务', '商机跟进'
        ]
        for word in domain_words:
            jieba.add_word(word)

    def _load_custom_rules(self):
        if not self.db_session:
            return

        try:
            from models import CustomCategoryRule, CustomTagWord

            custom_rules = self.db_session.query(CustomCategoryRule).filter(
                CustomCategoryRule.is_enabled == True
            ).all()

            for rule in custom_rules:
                if rule.category not in self.category_keywords:
                    self.category_keywords[rule.category] = {}
                self.category_keywords[rule.category][rule.keyword] = rule.weight
                jieba.add_word(rule.keyword)

            custom_tags = self.db_session.query(CustomTagWord).filter(
                CustomTagWord.is_enabled == True
            ).all()

            for tag in custom_tags:
                self.custom_tag_words.add(tag.word)
                jieba.add_word(tag.word)

        except Exception as e:
            print(f"加载自定义规则失败: {e}")

    def reload_custom_rules(self, db_session):
        self.db_session = db_session
        self._load_custom_rules()

    def _init_category_keywords(self) -> Dict[str, Dict[str, float]]:
        return {
            "技术文档": {
                "技术": 2.0, "架构": 2.5, "设计": 1.5, "代码": 2.0, "开发": 1.8,
                "接口": 1.5, "API": 2.0, "数据库": 2.0, "算法": 2.0, "系统": 1.2,
                "实现": 1.5, "配置": 1.3, "部署": 1.5, "运维": 1.8, "微服务": 2.5,
                "容器化": 2.5, "DevOps": 2.5, "Kubernetes": 3.0, "Docker": 2.8,
                "API网关": 2.5, "负载均衡": 2.3, "熔断降级": 2.5, "服务发现": 2.3,
                "技术架构": 2.8, "系统架构": 2.5, "数据架构": 2.3, "应用架构": 2.2,
                "代码审查": 2.0, "单元测试": 1.8, "集成测试": 1.8, "性能优化": 2.0,
                "安全漏洞": 2.2, "加密算法": 2.3, "数据结构": 2.0
            },
            "产品文档": {
                "产品": 2.0, "需求": 1.8, "功能": 1.5, "用户": 1.2, "体验": 1.8,
                "原型": 2.0, "迭代": 1.8, "版本": 1.2, "PRD": 2.5, "规划": 1.5,
                "产品需求": 2.8, "用户故事": 2.5, "验收标准": 2.3, "迭代计划": 2.2,
                "用户体验": 2.5, "交互设计": 2.3, "产品经理": 2.0, "产品规划": 2.2,
                "竞品分析": 1.8, "用户调研": 2.0, "需求分析": 2.3, "功能设计": 2.0,
                "原型设计": 2.2, "可用性测试": 2.0, "A/B测试": 2.0, "用户反馈": 1.8
            },
            "会议纪要": {
                "会议": 2.5, "纪要": 2.5, "讨论": 1.5, "决议": 2.0, "参会": 2.0,
                "时间": 1.0, "议题": 1.8, "汇报": 1.5, "总结": 1.2, "出席": 1.8,
                "缺席": 1.5, "记录": 1.5, "主持人": 2.0, "记录人": 2.0, "会议议程": 2.5,
                "会议主题": 2.3, "会议结论": 2.5, "行动项": 2.3, "责任人": 2.0,
                "完成时间": 2.0, "会议地点": 1.8, "会议通知": 2.0
            },
            "管理制度": {
                "制度": 2.5, "规定": 2.0, "规范": 2.0, "流程": 2.0, "管理": 1.8,
                "办法": 2.0, "守则": 2.0, "权限": 2.0, "审批": 2.0, "规则": 1.8,
                "标准": 1.5, "政策": 1.8, "条例": 2.0, "规章": 2.0, "管理制度": 2.8,
                "管理办法": 2.8, "实施细则": 2.5, "操作规程": 2.5, "工作流程": 2.3,
                "审批流程": 2.5, "权限管理": 2.3, "规章制度": 2.5, "员工手册": 2.3
            },
            "财务报表": {
                "财务": 2.5, "报表": 2.5, "预算": 2.0, "成本": 2.0, "收入": 2.0,
                "利润": 2.5, "审计": 2.5, "税务": 2.3, "资产": 2.0, "负债": 2.0,
                "财务分析": 2.8, "资产负债": 2.8, "现金流量": 2.8, "利润分配": 2.5,
                "成本核算": 2.5, "财务报表": 3.0, "资产负债表": 3.0, "利润表": 2.8,
                "现金流量表": 2.8, "所有者权益": 2.5, "会计科目": 2.3, "记账凭证": 2.3,
                "财务预算": 2.5, "成本控制": 2.3, "财务指标": 2.5, "财务分析报告": 2.8
            },
            "人事资料": {
                "人事": 2.5, "招聘": 2.0, "绩效": 2.0, "薪酬": 2.0, "培训": 2.0,
                "员工": 1.5, "考核": 2.0, "晋升": 2.0, "离职": 2.0, "入职": 1.8,
                "绩效考核": 2.5, "薪酬福利": 2.5, "培训发展": 2.3, "招聘配置": 2.5,
                "员工关系": 2.3, "人力资源": 2.5, "HR": 2.0, "人才招聘": 2.3,
                "面试评估": 2.3, "录用审批": 2.2, "转正定级": 2.2, "调岗调薪": 2.3,
                "离职手续": 2.3, "考勤管理": 2.0, "假期管理": 2.0, "社保公积金": 2.3
            },
            "项目报告": {
                "项目": 2.0, "进度": 2.0, "里程碑": 2.5, "风险": 1.8, "资源": 1.5,
                "交付": 2.0, "验收": 2.0, "复盘": 2.3, "项目管理": 2.5, "风险管理": 2.3,
                "质量管理": 2.3, "范围管理": 2.3, "时间管理": 2.3, "项目进度": 2.5,
                "项目计划": 2.5, "项目报告": 2.8, "项目总结": 2.5, "项目验收": 2.5,
                "项目交付": 2.3, "项目风险": 2.3, "项目资源": 2.0, "项目成本": 2.3,
                "项目质量": 2.3, "项目团队": 2.0, "甘特图": 2.3, "WBS": 2.3, "关键路径": 2.3
            },
            "市场分析": {
                "市场": 2.0, "竞品": 2.0, "分析": 1.2, "趋势": 1.8, "调研": 2.0,
                "数据": 1.0, "营销": 1.8, "推广": 1.8, "市场调研": 2.5, "竞品分析": 2.5,
                "用户画像": 2.5, "营销策略": 2.3, "品牌推广": 2.3, "市场份额": 2.5,
                "市场定位": 2.5, "目标市场": 2.3, "市场细分": 2.3, "市场预测": 2.3,
                "行业分析": 2.3, "竞争分析": 2.3, "SWOT分析": 2.5, "PEST分析": 2.5,
                "市场占有率": 2.5, "增长率": 2.0, "市场规模": 2.3, "市场趋势": 2.3
            },
            "客户资料": {
                "客户": 2.5, "合同": 2.5, "需求": 1.2, "对接": 2.0, "服务": 1.5,
                "反馈": 1.5, "商机": 2.3, "跟进": 1.8, "客户关系": 2.5, "合同管理": 2.5,
                "需求对接": 2.3, "售后服务": 2.3, "商机跟进": 2.3, "客户资料": 2.8,
                "客户信息": 2.5, "客户档案": 2.5, "客户分类": 2.3, "客户分级": 2.3,
                "客户满意度": 2.5, "客户投诉": 2.3, "客户回访": 2.3, "客户关怀": 2.0,
                "销售合同": 2.5, "采购合同": 2.3, "合同条款": 2.3, "合同审批": 2.3,
                "CRM": 2.0, "客户管理": 2.5
            },
            "其他": {}
        }

    async def process_document(self, title: str, content: str) -> Dict[str, Any]:
        if self.use_llm:
            return await self._process_with_llm(title, content)
        else:
            return self._process_without_llm(title, content)

    async def _process_with_llm(self, title: str, content: str) -> Dict[str, Any]:
        max_content_length = 6000
        truncated_content = content[:max_content_length] if len(content) > max_content_length else content

        prompt = f"""请分析以下文档内容，完成智能处理。

文档标题: {title}
文档内容:
{truncated_content}

请以严格的JSON格式返回以下信息：
1. category: 从以下类别中选择最匹配的一个 [{', '.join(CATEGORIES)}]。
   分类判断依据：
   - 技术文档：包含代码、架构、API、数据库、算法、开发等技术内容
   - 产品文档：包含产品需求、功能设计、用户体验、PRD等内容
   - 会议纪要：包含会议、讨论、决议、参会等内容
   - 管理制度：包含制度、规定、流程、审批、权限等内容
   - 财务报表：包含财务、报表、预算、成本、审计等内容
   - 人事资料：包含人事、招聘、绩效、薪酬、员工等内容
   - 项目报告：包含项目、进度、里程碑、风险、交付等内容
   - 市场分析：包含市场、竞品、分析、调研、营销等内容
   - 客户资料：包含客户、合同、需求、服务、商机等内容

2. keywords: 提取8-12个最关键的关键词（数组格式），要求：
   - 选择有实际意义的名词或名词短语
   - 避免选择通用词（如"公司"、"项目"、"工作"等）
   - 优先选择文档中出现频率高且有区分度的词

3. tags: 生成3-5个自定义标签，要求：
   - 标签应具有分类意义，能够代表文档的核心主题
   - 避免与keywords重复
   - 标签应简洁，通常2-4个字
   - 可以从文档的重要概念、领域、类型等角度生成

4. summary: 生成100-200字的文档摘要，要求：
   - 准确概括文档的核心内容
   - 语言简洁流畅
   - 包含文档的主要信息点

只返回JSON，不要有其他解释文字。"""

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    self.api_url,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {self.api_key}"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": "你是一个专业的文档处理助手，擅长文档分类、关键词提取和摘要生成。请严格按照要求返回JSON格式结果。"},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.2,
                        "max_tokens": 1000
                    }
                )
                if response.status_code == 200:
                    result = response.json()
                    content_text = result["choices"][0]["message"]["content"]
                    content_text = re.sub(r'^```json\s*|\s*```$', '', content_text.strip())
                    parsed = json.loads(content_text)

                    keywords = self._clean_keywords(parsed.get("keywords", []))
                    tags = self._clean_tags(parsed.get("tags", []), keywords)

                    return {
                        "category": parsed.get("category", "其他"),
                        "keywords": keywords,
                        "tags": tags,
                        "summary": parsed.get("summary", "")
                    }
        except Exception as e:
            print(f"LLM调用失败: {e}")

        return self._process_without_llm(title, content)

    def _process_without_llm(self, title: str, content: str) -> Dict[str, Any]:
        category = self._classify_category(title, content)
        keywords = self._extract_keywords(title, content)
        tags = self._generate_tags(title, content, category, keywords)
        summary = self._generate_summary(title, content)

        return {
            "category": category,
            "keywords": keywords,
            "tags": tags,
            "summary": summary
        }

    def _classify_category(self, title: str, content: str) -> str:
        full_text = title + " " + content
        scores = {}

        for category, keyword_weights in self.category_keywords.items():
            score = 0.0
            for keyword, weight in keyword_weights.items():
                count = len(re.findall(re.escape(keyword), full_text))
                if count > 0:
                    score += count * weight
            scores[category] = score

        sorted_categories = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        if not sorted_categories or sorted_categories[0][1] == 0:
            return "其他"

        best_score = sorted_categories[0][1]
        second_score = sorted_categories[1][1] if len(sorted_categories) > 1 else 0

        if best_score < 1.0:
            return "其他"

        if second_score > 0 and best_score / second_score < 1.3:
            return self._disambiguate_category(full_text, sorted_categories[:3])

        return sorted_categories[0][0]

    def _disambiguate_category(self, text: str, candidates: List[Tuple[str, float]]) -> str:
        disambiguation_rules = {
            ("技术文档", "产品文档"): {
                "技术文档": ["代码", "接口", "API", "数据库", "算法", "部署", "运维", "配置", "实现"],
                "产品文档": ["需求", "功能", "用户体验", "原型", "PRD", "验收标准"]
            },
            ("项目报告", "会议纪要"): {
                "项目报告": ["进度", "里程碑", "风险", "交付", "验收", "复盘", "甘特图"],
                "会议纪要": ["会议", "参会", "决议", "议题", "出席", "会议议程"]
            },
            ("财务报表", "人事资料"): {
                "财务报表": ["财务", "报表", "预算", "成本", "利润", "审计", "税务"],
                "人事资料": ["招聘", "绩效", "薪酬", "培训", "考核", "晋升", "离职"]
            },
            ("市场分析", "客户资料"): {
                "市场分析": ["市场", "竞品", "调研", "营销策略", "用户画像", "市场份额"],
                "客户资料": ["客户", "合同", "商机", "跟进", "售后服务"]
            }
        }

        for (cat1, cat2), rules in disambiguation_rules.items():
            cat_names = [c[0] for c in candidates]
            if cat1 in cat_names and cat2 in cat_names:
                score1 = sum(text.count(kw) for kw in rules[cat1])
                score2 = sum(text.count(kw) for kw in rules[cat2])
                return cat1 if score1 >= score2 else cat2

        return candidates[0][0]

    def _extract_keywords(self, title: str, content: str) -> List[str]:
        full_text = title + " " + content

        stopwords = self._get_stopwords()
        generic_words = {
            '公司', '项目', '工作', '相关', '进行', '需要', '使用', '通过',
            '根据', '包括', '主要', '以及', '以下', '以上', '其他', '可能',
            '提供', '支持', '实现', '完成', '确保', '加强', '提高', '促进',
            '推动', '开展', '落实', '制定', '建立', '完善', '优化', '提升'
        }
        stopwords.update(generic_words)

        jieba_keywords = jieba.analyse.extract_tags(
            full_text,
            topK=20,
            withWeight=True,
            allowPOS=('n', 'vn', 'v', 'nr', 'ns', 'nt', 'nz')
        )

        filtered_keywords = []
        for word, weight in jieba_keywords:
            if word not in stopwords and len(word) > 1 and not word.isdigit():
                filtered_keywords.append((word, weight))

        if len(filtered_keywords) < 5:
            words = jieba.lcut(full_text)
            filtered = [w for w in words if w not in stopwords and len(w) > 1 and not w.isdigit()]
            counter = Counter(filtered)
            most_common = counter.most_common(15)
            filtered_keywords = [(w, c) for w, c in most_common]

        keywords = [w for w, _ in filtered_keywords[:12]]
        return self._clean_keywords(keywords)

    def _clean_keywords(self, keywords: List[str]) -> List[str]:
        stopwords = self._get_stopwords()
        generic_words = {
            '公司', '项目', '工作', '相关', '进行', '需要', '使用', '通过',
            '根据', '包括', '主要', '以及', '以下', '以上', '其他', '可能',
            '提供', '支持', '实现', '完成', '确保', '加强', '提高', '促进',
            '推动', '开展', '落实', '制定', '建立', '完善', '优化', '提升',
            '发展', '情况', '问题', '方面', '方式', '方法', '过程', '结果',
            '内容', '部分', '基础', '前提', '条件', '因素', '影响', '作用',
            '意义', '目的', '目标', '任务', '职责', '权限', '范围', '领域'
        }
        stopwords.update(generic_words)

        cleaned = []
        for kw in keywords:
            kw = kw.strip()
            if (kw and len(kw) > 1 and
                kw not in stopwords and
                not kw.isdigit() and
                kw not in cleaned):
                cleaned.append(kw)

        return cleaned[:12]

    def _generate_tags(self, title: str, content: str, category: str, keywords: List[str]) -> List[str]:
        tags = []

        if category and category != "其他":
            tags.append(category)

        if keywords:
            keyword_set = set(keywords)
            stopwords = self._get_stopwords()

            important_keywords = []
            for kw in keywords:
                if kw not in stopwords and len(kw) > 1:
                    count = len(re.findall(re.escape(kw), title + " " + content))
                    if count >= 2:
                        important_keywords.append((kw, count))

            important_keywords.sort(key=lambda x: x[1], reverse=True)

            for kw, _ in important_keywords[:3]:
                if kw not in tags:
                    tags.append(kw)

        special_tags = []
        if re.search(r'紧急|重要|优先|立即|马上|尽快', title + " " + content):
            special_tags.append("紧急")
        if re.search(r'待办|待处理|待跟进|未完成', title + " " + content):
            special_tags.append("待办")
        if re.search(r'机密|保密|内部|限制|敏感', title + " " + content):
            special_tags.append("内部")
        if re.search(r'年度|季度|月度|周报|月报', title + " " + content):
            if "年度" in title + content:
                special_tags.append("年度")
            elif "季度" in title + content:
                special_tags.append("季度")

        for tag in special_tags:
            if tag not in tags:
                tags.append(tag)

        return list(dict.fromkeys(tags))[:5]

    def _clean_tags(self, tags: List[str], keywords: List[str]) -> List[str]:
        stopwords = self._get_stopwords()
        cleaned = []
        keyword_set = set(keywords)

        for tag in tags:
            tag = tag.strip()
            if (tag and len(tag) > 1 and
                tag not in stopwords and
                tag not in cleaned):
                if tag not in keyword_set or len(cleaned) < 2:
                    cleaned.append(tag)

        return list(dict.fromkeys(cleaned))[:5]

    def _generate_summary(self, title: str, content: str) -> str:
        sentences = re.split(r'[。！？.!?\n]', content)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return title

        if len(sentences) <= 3:
            return "。".join(sentences)[:200]

        full_text = title + " " + content
        keywords = jieba.analyse.extract_tags(full_text, topK=20, withWeight=True)
        keyword_weights = {k: v for k, v in keywords}

        sentence_scores = []
        for i, sentence in enumerate(sentences[:15]):
            score = 0.0
            words = jieba.lcut(sentence)
            for word in words:
                if word in keyword_weights:
                    score += keyword_weights[word]

            if i == 0:
                score *= 1.5
            elif i == 1:
                score *= 1.2
            elif i < 5:
                score *= 1.0
            else:
                score *= 0.8

            if len(sentence) < 10 or len(sentence) > 100:
                score *= 0.7

            sentence_scores.append((score, i, sentence))

        sentence_scores.sort(key=lambda x: x[0], reverse=True)
        top_sentences = sentence_scores[:3]
        top_sentences.sort(key=lambda x: x[1])

        summary = "。".join([s[2] for s in top_sentences])
        if len(summary) > 200:
            summary = summary[:197] + "..."

        return summary or title

    def _get_stopwords(self) -> set:
        default_stopwords = {
            '的', '了', '和', '是', '就', '都', '而', '及', '与', '在', '这', '那', '有',
            '也', '为', '对', '等', '把', '被', '让', '给', '从', '到', '说', '要', '去',
            '你', '我', '他', '她', '它', '我们', '你们', '他们', '一个', '一些', '一样',
            '什么', '怎么', '这样', '那样', '因为', '所以', '但是', '如果', '可以', '可能',
            '或者', '还是', '已经', '正在', '将会', '不是', '没有', '不会', '不能', '这个',
            '那个', '这里', '那里', '时候', '时间', '地方', '东西', '事情', '问题', '方面'
        }
        return default_stopwords

    def update_category_keywords(self, category: str, keywords: List[str]):
        if category in self.category_keywords:
            for kw in keywords:
                if kw not in self.category_keywords[category]:
                    self.category_keywords[category][kw] = 1.5
