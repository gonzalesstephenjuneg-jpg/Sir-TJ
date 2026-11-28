import json
import os
import sqlite3
from typing import Any, Dict, List, Optional

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "studeasy.db")
SCHEMA_PATH = os.path.join(BASE_DIR, "schema.sql")

SAMPLE_EXAM_NOTES = """Photosynthesis: The biochemical process by which green plants, algae, and cyanobacteria convert light energy into chemical energy stored as glucose.
Mitochondria: Membrane-bound organelles known as the powerhouse of the cell because they generate most of the cell's supply of ATP through aerobic cellular respiration.
DNA (Deoxyribonucleic Acid) is defined as the double-helix hereditary molecule that carries the genetic instructions for growth, development, and reproduction in all living organisms.
Mitosis: A type of eukaryotic cell division that produces two genetically identical diploid daughter cells essential for tissue growth and repair.
Meiosis refers to the specialized two-stage cell division process that reduces chromosome number by 50%, yielding four genetically unique haploid gametes.
Homeostasis is defined as the dynamic physiological process by which living organisms maintain stable internal conditions despite external environmental fluctuations.
Enzymes are biological protein catalysts that accelerate biochemical reactions by lowering the activation energy barrier without being consumed.
Osmosis: The passive diffusion of water molecules across a selectively permeable membrane from a region of lower solute concentration to higher solute concentration.
Object-Oriented Programming (OOP) is a software design paradigm organized around objects combining data attributes and methods, built on encapsulation, inheritance, polymorphism, and abstraction.
Encapsulation refers to bundling data attributes and methods inside a single class while restricting direct external access to internal state.
Inheritance is an OOP mechanism in which a child subclass acquires attributes and methods from a parent base class to promote modular code reuse.
Polymorphism allows objects of different subclasses to respond to the same method call through method overriding and dynamic dispatch.
Abstraction is defined as hiding low-level implementation complexity behind a clean abstract interface or base class.
CPU (Central Processing Unit) is known as the brain of a computer because it executes instructions via the fetch-decode-execute cycle.
RAM (Random Access Memory): Volatile primary system memory that temporarily holds active program instructions and working data for rapid CPU access.
Algorithm: A finite, well-defined sequence of unambiguous computational steps designed to solve a specific problem.
Big O Notation describes the asymptotic upper bound of an algorithm's time complexity or space complexity as input size approaches infinity.
Covalent Bond: A strong chemical bond formed when two nonmetal atoms share one or more pairs of valence electrons.
Ionic Bond is defined as the electrostatic attraction between oppositely charged cations and anions formed by complete electron transfer.
Avogadro's Number equals 6.022 x 10^23 elementary entities per mole of a substance in chemistry.
Catalyst: A substance that increases the rate of a chemical reaction by providing an alternative pathway with lower activation energy.
Endothermic Reaction refers to a chemical process that absorbs thermal energy from its surroundings, resulting in a positive enthalpy change.
Philippine Independence was proclaimed on June 12, 1898, in Kawit, Cavite by General Emilio Aguinaldo, ending more than 300 years of Spanish rule.
Graciano López Jaena founded the reformist newspaper La Solidaridad in Barcelona in 1889 and became famous as a foremost orator from Jaro, Iloilo.
José Rizal published Noli Me Tángere in 1887 and El Filibusterismo in 1891, exposing colonial abuses in the Philippines.
The 1987 Philippine Constitution serves as the supreme fundamental law of the Republic of the Philippines, ratified after the 1986 People Power Revolution.
The Treaty of Paris was signed on December 10, 1898, transferring sovereignty over the Philippine archipelago from Spain to the United States.
The Malolos Republic, established on January 23, 1899, is recognized as the first constitutional democratic republic in Asia."""


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema_sql = f.read()
    with get_connection() as conn:
        conn.executescript(schema_sql)


def save_study_set(
    raw_notes: str,
    quiz: List[Dict[str, Any]],
    flashcards: List[Dict[str, Any]],
    min_items: int = 20,
    title: str = "StudEasy Reviewer",
    source_filename: Optional[str] = None,
) -> int:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO study_sets (title, source_filename, raw_notes, min_items)
            VALUES (?, ?, ?, ?)
            """,
            (title, source_filename, raw_notes, min_items),
        )
        study_set_id = cur.lastrowid

        for idx, q in enumerate(quiz, start=1):
            cur.execute(
                """
                INSERT INTO quiz_questions (
                    study_set_id, question_order, question_type, priority_tier,
                    prompt, options_json, correct_answer, explanation
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    study_set_id,
                    idx,
                    q["type"],
                    q["priority"],
                    q["question"],
                    json.dumps(q["options"]),
                    q["answer"],
                    q["explanation"],
                ),
            )

        for idx, c in enumerate(flashcards, start=1):
            cur.execute(
                """
                INSERT INTO flashcards (
                    study_set_id, card_order, front_prompt, back_answer,
                    source_context, priority_tier, tag
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    study_set_id,
                    idx,
                    c["front"],
                    c["back"],
                    c.get("context", ""),
                    c["priority"],
                    c["tag"],
                ),
            )

        conn.commit()
        return study_set_id


def load_latest_study_set() -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM study_sets ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if not row:
            return None

        study_set_id = row["id"]
        q_rows = conn.execute(
            "SELECT * FROM quiz_questions WHERE study_set_id = ? ORDER BY question_order ASC",
            (study_set_id,),
        ).fetchall()
        c_rows = conn.execute(
            "SELECT * FROM flashcards WHERE study_set_id = ? ORDER BY card_order ASC",
            (study_set_id,),
        ).fetchall()

        quiz = [
            {
                "id": r["question_order"],
                "type": r["question_type"],
                "priority": r["priority_tier"],
                "question": r["prompt"],
                "options": json.loads(r["options_json"]),
                "answer": r["correct_answer"],
                "explanation": r["explanation"],
            }
            for r in q_rows
        ]

        flashcards = [
            {
                "id": r["card_order"],
                "front": r["front_prompt"],
                "back": r["back_answer"],
                "context": r["source_context"] or "",
                "priority": r["priority_tier"],
                "tag": r["tag"],
            }
            for r in c_rows
        ]

        return {
            "study_set_id": study_set_id,
            "title": row["title"],
            "source_filename": row["source_filename"],
            "raw_notes": row["raw_notes"],
            "quiz": quiz,
            "flashcards": flashcards,
        }


def save_quiz_attempt(
    study_set_id: Optional[int], score: int, total: int, percentage: int
) -> int:
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO quiz_attempts (study_set_id, score, total_questions, percentage)
            VALUES (?, ?, ?, ?)
            """,
            (study_set_id, score, total, percentage),
        )
        conn.commit()
        return cur.lastrowid
