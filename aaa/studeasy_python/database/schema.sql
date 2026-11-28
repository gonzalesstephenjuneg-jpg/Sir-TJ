



CREATE TABLE IF NOT EXISTS study_sets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title VARCHAR(255) NOT NULL,
    source_filename VARCHAR(255),
    raw_notes TEXT NOT NULL,
    min_items INTEGER DEFAULT 20,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS quiz_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    study_set_id INTEGER NOT NULL,
    question_order INTEGER NOT NULL,
    question_type VARCHAR(50) NOT NULL,
    priority_tier VARCHAR(50) NOT NULL,
    prompt TEXT NOT NULL,
    options_json TEXT NOT NULL,
    correct_answer TEXT NOT NULL,
    explanation TEXT NOT NULL,
    FOREIGN KEY (study_set_id) REFERENCES study_sets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS flashcards (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    study_set_id INTEGER NOT NULL,
    card_order INTEGER NOT NULL,
    front_prompt TEXT NOT NULL,
    back_answer TEXT NOT NULL,
    source_context TEXT,
    priority_tier VARCHAR(50) NOT NULL,
    tag VARCHAR(50) NOT NULL,
    FOREIGN KEY (study_set_id) REFERENCES study_sets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS quiz_attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    study_set_id INTEGER,
    score INTEGER NOT NULL,
    total_questions INTEGER NOT NULL,
    percentage INTEGER NOT NULL,
    completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (study_set_id) REFERENCES study_sets(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_quiz_study_set ON quiz_questions(study_set_id);
CREATE INDEX IF NOT EXISTS idx_flashcards_study_set ON flashcards(study_set_id);
CREATE INDEX IF NOT EXISTS idx_attempts_study_set ON quiz_attempts(study_set_id);
