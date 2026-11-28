import math
import random
import re
from collections import Counter
from typing import Any, Dict, List, Optional, Tuple

STOPWORDS = {
    "a","about","above","after","again","against","all","am","an","and",
    "any","are","as","at","be","because","been","before","being","below",
    "between","both","but","by","can","could","did","do","does","doing",
    "down","during","each","few","for","from","further","had","has","have",
    "having","he","her","here","hers","herself","him","himself","his","how",
    "i","if","in","into","is","it","its","itself","just","may","me","might",
    "more","most","must","my","myself","no","nor","not","now","of","off",
    "on","once","only","or","other","our","ours","out","over","own","same",
    "shall","she","should","so","some","such","than","that","the","their",
    "theirs","them","themselves","then","there","these","they","this","those",
    "through","to","too","under","until","up","very","was","we","were",
    "what","when","where","which","while","who","whom","why","will","with",
    "would","you","your","yours","also","many","much","one","two","three",
    "first","second","third","used","using","use","make","made","well",
    "example","examples","however","therefore","thus","often","usually","called"
}

EXAM_SIGNAL_WORDS = [
    "is defined as", "defined as", "refers to", "known as", "called", "means",
    "process of", "consists of", "divided into", "types of", "causes",
    "results in", "leads to", "essential", "primary", "main", "major",
    "function", "purpose", "formula", "law of", "principle", "theory",
    "discovered", "invented", "established", "difference between", "unlike",
    "whereas", "responsible for", "characterized by", "proclaimed", "published",
    "founded", "ratified", "equals", "recognized as"
]

DEF_COLON_REGEX = re.compile(
    r"^([A-Z][A-Za-z0-9\s\-()'’/]{1,58}?)\s*(?::|—|–|-)\s+(.{18,})$"
)
DEF_VERB_REGEX = re.compile(
    r"^(?:The\s+|A\s+|An\s+)?([A-Z][A-Za-z0-9\s\-()'’/]{1,58}?)\s+"
    r"(?:is defined as|refers to|is known as|means|is a|is an|is the|are the|are)\s+(.{15,})$",
    re.IGNORECASE,
)


def shuffle_list(items: List[Any]) -> List[Any]:
    copy = list(items)
    random.shuffle(copy)
    return copy


class ExamPriorityEngine:
    """Offline Python NLP engine for exam-prioritized quizzes & flashcards."""

    def __init__(self, raw_text: str):
        self.raw_text = raw_text or ""
        self.sentences = self._extract_clean_sentences(self.raw_text)
        self.term_weights = self._compute_tfidf_weights(self.sentences)

    def _clean_line(self, line: str) -> str:
        line = re.sub(r"^[\s•●▪▫\-–—*\d.)]+", "", line)
        line = re.sub(r"\s+", " ", line)
        return line.strip()

    def _extract_clean_sentences(self, text: str) -> List[str]:
        blocks: List[str] = []
        for raw_line in text.splitlines():
            cleaned = self._clean_line(raw_line)
            if len(cleaned) >= 20:
                blocks.append(cleaned)

        result: List[str] = []
        for block in blocks:
            if ":" in block and len(block) < 300 and block.count(".") <= 1:
                result.append(block.rstrip(".") + ".")
                continue
            parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", block)
            for part in parts:
                part = part.strip()
                if 24 <= len(part) <= 420 and len(part.split()) >= 5:
                    if not re.search(r"[.!?]$", part):
                        part += "."
                    result.append(part)

        seen = set()
        unique: List[str] = []
        for s in result:
            key = s.lower()
            if key not in seen:
                seen.add(key)
                unique.append(s)
        return unique

    def _tokenize(self, text: str) -> List[str]:
        return re.findall(r"\b[A-Za-z][A-Za-z0-9'-]{2,}\b", text)

    def _compute_tfidf_weights(self, sentences: List[str]) -> Dict[str, float]:
        tf: Counter = Counter()
        df: Counter = Counter()
        total_docs = max(len(sentences), 1)

        for sent in sentences:
            tokens = [
                t.lower() for t in self._tokenize(sent) if t.lower() not in STOPWORDS
            ]
            for tok in tokens:
                tf[tok] += 1
            for tok in set(tokens):
                df[tok] += 1

        weights: Dict[str, float] = {}
        for word, freq in tf.items():
            idf = math.log((total_docs + 1) / (df[word] + 1)) + 1.0
            tech_bonus = 1.25 if len(word) >= 7 else 1.0
            weights[word] = freq * idf * tech_bonus
        return weights

    def _score_sentence(self, sentence: str) -> float:
        lower = sentence.lower()
        score = 0.0

        for cue in EXAM_SIGNAL_WORDS:
            if cue in lower:
                score += 3.5

        if DEF_COLON_REGEX.match(sentence) or DEF_VERB_REGEX.match(sentence):
            score += 5.2
        if re.search(r"\b(1[0-9]{3}|20[0-2][0-9])\b", sentence):
            score += 3.0
        if re.search(r"\b\d+(?:\.\d+)?%?\b", sentence):
            score += 2.2
        if re.search(r"\b[A-Z]{2,6}\b", sentence):
            score += 2.6

        domain_tokens = [
            t.lower() for t in self._tokenize(sentence) if t.lower() not in STOPWORDS
        ]
        if domain_tokens:
            avg_weight = sum(self.term_weights.get(t, 0.0) for t in domain_tokens) / len(domain_tokens)
            score += min(avg_weight, 6.0)

        if re.match(r"^(This|These|It|They|He|She)\s+", sentence):
            score -= 2.5

        return round(score, 2)

    def _extract_definition(self, sentence: str) -> Optional[Tuple[str, str]]:
        clean = sentence.rstrip(".")
        pronouns = {"this", "that", "it", "they", "these", "those", "there"}
        for pattern in (DEF_COLON_REGEX, DEF_VERB_REGEX):
            match = pattern.match(clean)
            if match:
                term = match.group(1).strip(" \"'")
                definition = match.group(2).strip()
                words = len(term.split())
                low = term.lower()
                if 1 <= words <= 7 and len(term) >= 2 and low not in STOPWORDS and low not in pronouns:
                    return term, definition
        return None

    def _extract_answer_candidates(self, sentence: str) -> List[Dict[str, Any]]:
        candidates: List[Dict[str, Any]] = []

        for m in re.finditer(r"\b(1[0-9]{3}|20[0-2][0-9])\b", sentence):
            candidates.append({"ans": m.group(1), "cat": "year", "score": 9.0})

        for m in re.finditer(
            r"\b(\d+(?:\.\d+)?(?:\s?%|\s?(?:kg|mg|km|cm|mm|m|s|Hz|V|W|°C|°F)))\b",
            sentence,
        ):
            candidates.append({"ans": m.group(1), "cat": "number", "score": 8.5})

        ignored_acronyms = {"THE", "AND", "FOR", "NOT", "ARE", "BUT", "YOU", "ALL", "CAN"}
        for m in re.finditer(r"\b([A-Z]{2,6})\b", sentence):
            if m.group(1) not in ignored_acronyms:
                candidates.append({"ans": m.group(1), "cat": "acronym", "score": 8.2})

        for m in re.finditer(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,2})\b", sentence):
            if m.start() > 0:
                candidates.append({"ans": m.group(1), "cat": "phrase", "score": 7.9})

        for tok in self._tokenize(sentence):
            low = tok.lower()
            if low not in STOPWORDS and len(tok) >= 4:
                weight = self.term_weights.get(low, 0.0)
                if weight >= 1.4:
                    candidates.append({"ans": tok, "cat": "keyword", "score": weight})

        best_by_key: Dict[str, Dict[str, Any]] = {}
        for item in candidates:
            key = item["ans"].lower()
            if key not in best_by_key or item["score"] > best_by_key[key]["score"]:
                best_by_key[key] = item

        return sorted(best_by_key.values(), key=lambda x: x["score"], reverse=True)

    @staticmethod
    def _priority_tier(score: float) -> str:
        if score >= 9.0:
            return "High Yield"
        if score >= 5.5:
            return "Likely Exam Topic"
        return "Core Review"

    def generate(self, min_items: int = 20) -> Dict[str, Any]:
        if not self.sentences:
            return {
                "quiz": [],
                "flashcards": [],
                "warning": "Not enough readable sentences found.",
            }

        ranked = sorted(
            [(s, self._score_sentence(s)) for s in self.sentences],
            key=lambda x: x[1],
            reverse=True,
        )

        term_pool: List[str] = []
        category_pools: Dict[str, set] = {
            "year": set(),
            "number": set(),
            "acronym": set(),
            "phrase": set(),
            "keyword": set(),
        }

        definitions: List[Dict[str, Any]] = []
        for sent, score in ranked:
            extracted = self._extract_definition(sent)
            if extracted:
                term, definition = extracted
                definitions.append(
                    {"term": term, "definition": definition, "sent": sent, "score": score}
                )
                term_pool.append(term)
            for cand in self._extract_answer_candidates(sent):
                category_pools[cand["cat"]].add(cand["ans"])

        fallback_keywords = [
            w.capitalize()
            for w, _ in sorted(self.term_weights.items(), key=lambda x: x[1], reverse=True)
            if len(w) >= 4
        ]

        def get_distractors(correct_answer: str, category: str, count: int = 3) -> List[str]:
            correct_low = correct_answer.lower()
            chosen: List[str] = []
            seen = {correct_low}

            if category == "term":
                pool = list(term_pool) + list(category_pools["phrase"]) + list(category_pools["keyword"])
            else:
                pool = list(category_pools.get(category, set()))

            if category == "year" and len(pool) < 4 and re.fullmatch(r"\d{4}", correct_answer):
                yr = int(correct_answer)
                for offset in (-12, -6, -3, 3, 6, 12):
                    if 1000 <= yr + offset <= 2026:
                        pool.append(str(yr + offset))

            for candidate in shuffle_list(pool):
                low = candidate.lower()
                if low not in seen and correct_low not in low and low not in correct_low:
                    seen.add(low)
                    chosen.append(candidate)
                    if len(chosen) == count:
                        return chosen

            for kw in fallback_keywords:
                low = kw.lower()
                if low not in seen and correct_low not in low and low not in correct_low:
                    seen.add(low)
                    chosen.append(kw)
                    if len(chosen) == count:
                        return chosen

            return chosen

        quiz: List[Dict[str, Any]] = []
        flashcards: List[Dict[str, Any]] = []
        used_quiz_keys = set()
        used_card_keys = set()

                                                                 
        for item in definitions:
            term = item["term"]
            definition = item["definition"]
            sent = item["sent"]
            priority = self._priority_tier(item["score"])

            if term.lower() not in used_card_keys:
                used_card_keys.add(term.lower())
                cap_def = definition[0].upper() + definition[1:] if definition else definition
                flashcards.append(
                    {
                        "id": len(flashcards) + 1,
                        "front": f"What is {term}?",
                        "back": cap_def,
                        "context": sent,
                        "priority": priority,
                        "tag": "Key Concept",
                    }
                )

            q_key = f"def:{term.lower()}"
            distractors = get_distractors(term, "term", 3)
            if q_key not in used_quiz_keys and len(distractors) == 3:
                used_quiz_keys.add(q_key)
                clean_def = definition.rstrip(".")
                quiz.append(
                    {
                        "id": len(quiz) + 1,
                        "type": "Multiple Choice",
                        "priority": priority,
                        "question": f'Which concept is described as:\n"{clean_def}"?',
                        "options": shuffle_list(distractors + [term]),
                        "answer": term,
                        "explanation": sent,
                    }
                )

                                          
        for sent, score in ranked:
            if len(quiz) >= min_items and len(flashcards) >= min_items:
                break
            priority = self._priority_tier(score)
            candidates = self._extract_answer_candidates(sent)[:2]

            for cand in candidates:
                if len(quiz) >= min_items and len(flashcards) >= min_items:
                    break
                ans, cat = cand["ans"], cand["cat"]
                pattern = re.compile(r"\b" + re.escape(ans) + r"\b")
                if not pattern.search(sent):
                    continue
                blanked = pattern.sub("________", sent, count=1)

                q_key = f"cloze:{ans.lower()}:{sent[:40].lower()}"
                if len(quiz) < min_items and q_key not in used_quiz_keys:
                    distractors = get_distractors(ans, cat, 3)
                    if len(distractors) == 3:
                        used_quiz_keys.add(q_key)
                        quiz.append(
                            {
                                "id": len(quiz) + 1,
                                "type": "Exam Recall",
                                "priority": priority,
                                "question": f'Complete the exam statement accurately:\n"{blanked}"',
                                "options": shuffle_list(distractors + [ans]),
                                "answer": ans,
                                "explanation": sent,
                            }
                        )

                c_key = f"card:{ans.lower()}"
                if len(flashcards) < min_items and c_key not in used_card_keys:
                    used_card_keys.add(c_key)
                    flashcards.append(
                        {
                            "id": len(flashcards) + 1,
                            "front": f'Fill in the missing key term:\n"{blanked}"',
                            "back": ans,
                            "context": sent,
                            "priority": priority,
                            "tag": "Exam Recall",
                        }
                    )

                                                              
        if len(quiz) < min_items:
            for idx, (sent, score) in enumerate(ranked):
                if len(quiz) >= min_items:
                    break
                priority = self._priority_tier(score)
                candidates = self._extract_answer_candidates(sent)
                if not candidates:
                    continue

                if idx % 2 == 1:
                    ans, cat = candidates[0]["ans"], candidates[0]["cat"]
                    swaps = get_distractors(ans, cat, 1)
                    if not swaps:
                        continue
                    false_term = swaps[0]
                    mutated = re.sub(r"\b" + re.escape(ans) + r"\b", false_term, sent, count=1)
                    q_key = f"tf_false:{mutated[:50].lower()}"
                    if q_key in used_quiz_keys or mutated == sent:
                        continue
                    used_quiz_keys.add(q_key)
                    quiz.append(
                        {
                            "id": len(quiz) + 1,
                            "type": "True or False",
                            "priority": priority,
                            "question": f'True or False:\n"{mutated}"',
                            "options": ["True", "False"],
                            "answer": "False",
                            "explanation": f'False — the accurate term is "{ans}", not "{false_term}". Source fact: {sent}',
                        }
                    )
                else:
                    q_key = f"tf_true:{sent[:50].lower()}"
                    if q_key in used_quiz_keys:
                        continue
                    used_quiz_keys.add(q_key)
                    quiz.append(
                        {
                            "id": len(quiz) + 1,
                            "type": "True or False",
                            "priority": priority,
                            "question": f'True or False:\n"{sent}"',
                            "options": ["True", "False"],
                            "answer": "True",
                            "explanation": f"True — verified directly from your study notes: {sent}",
                        }
                    )

        if len(flashcards) < min_items:
            for sent, score in ranked:
                if len(flashcards) >= min_items:
                    break
                c_key = f"fact:{sent[:45].lower()}"
                if c_key in used_card_keys:
                    continue
                candidates = self._extract_answer_candidates(sent)
                if not candidates:
                    continue
                used_card_keys.add(c_key)
                flashcards.append(
                    {
                        "id": len(flashcards) + 1,
                        "front": f'What key exam fact is associated with "{candidates[0]["ans"]}"?',
                        "back": sent,
                        "context": "",
                        "priority": self._priority_tier(score),
                        "tag": "Core Fact",
                    }
                )

        for idx, q in enumerate(quiz, start=1):
            q["id"] = idx
        for idx, c in enumerate(flashcards, start=1):
            c["id"] = idx

        warning = None
        if len(quiz) < min_items or len(flashcards) < min_items:
            warning = (
                f"Your notes yielded {len(quiz)} unique quiz questions and "
                f"{len(flashcards)} flashcards. Paste more material to reach {min_items}+ items."
            )

        return {"quiz": quiz, "flashcards": flashcards, "warning": warning}
