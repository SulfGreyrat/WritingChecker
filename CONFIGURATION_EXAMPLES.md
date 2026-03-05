# Примеры конфигурации и настройки

## Стандартная конфигурация

### Базовые настройки (settings.json)

```json
{
  "neural_network": {
    "model": "local-model",
    "temperature": 0.35,
    "max_tokens": 800,
    "timeout": 180,
    "lm_studio_url": "http://localhost:1234"
  },
  "prompts": {
    "task1_system": "You are an IELTS Writing Task 1 examiner. Grade the essay based on the official IELTS band descriptors for Task 1.",
    "task2_system": "You are an IELTS Writing Task 2 examiner. Grade the essay based on the official IELTS band descriptors for Task 2.",
    "task1_template": "Please evaluate this Task 1 essay and provide scores for Task Achievement, Coherence and Cohesion, Lexical Resource, and Grammatical Range and Accuracy. Also provide an overall band score.",
    "task2_template": "Please evaluate this Task 2 essay and provide scores for Task Response, Coherence and Cohesion, Lexical Resource, and Grammatical Range and Accuracy. Also provide an overall band score."
  },
  "ui": {
    "theme": "light",
    "font_size": "medium",
    "animations": true
  }
}
```

## Продвинутые конфигурации

### Для разных типов моделей

#### GPT-4 подобные модели

```json
{
  "neural_network": {
    "model": "gpt-4-compatible",
    "temperature": 0.25,
    "max_tokens": 1000,
    "timeout": 240,
    "lm_studio_url": "http://localhost:1234"
  },
  "prompts": {
    "task1_system": "You are a professional IELTS examiner with 10 years of experience. Use the official IELTS band descriptors to evaluate Task 1 essays. Be strict but fair in your assessment.",
    "task2_system": "You are a professional IELTS examiner with 10 years of experience. Use the official IELTS band descriptors to evaluate Task 2 essays. Focus on task response and argumentation quality.",
    "task1_template": "Evaluate the Task 1 essay using the official IELTS band descriptors. Provide specific scores for:\n1. Task Achievement (0-9)\n2. Coherence and Cohesion (0-9)\n3. Lexical Resource (0-9)\n4. Grammatical Range and Accuracy (0-9)\n\nAlso provide:\n- Overall band score\n- Specific feedback on strengths and weaknesses\n- Suggestions for improvement\n- Examples of good and problematic sentences",
    "task2_template": "Evaluate the Task 2 essay using the official IELTS band descriptors. Provide specific scores for:\n1. Task Response (0-9)\n2. Coherence and Cohesion (0-9)\n3. Lexical Resource (0-9)\n4. Grammatical Range and Accuracy (0-9)\n\nAlso provide:\n- Overall band score\n- Assessment of argument quality and development\n- Feedback on essay structure and coherence\n- Suggestions for improvement"
  }
}
```

#### Меньшие модели (7B-13B параметров)

```json
{
  "neural_network": {
    "model": "llama-2-13b",
    "temperature": 0.45,
    "max_tokens": 600,
    "timeout": 180,
    "lm_studio_url": "http://localhost:1234"
  },
  "prompts": {
    "task1_system": "You are an IELTS examiner. Grade Task 1 essays based on official criteria. Be clear and specific in your feedback.",
    "task2_system": "You are an IELTS examiner. Grade Task 2 essays based on official criteria. Focus on task response and coherence.",
    "task1_template": "Grade this Task 1 essay:\n- Task Achievement: [score]\n- Coherence: [score]\n- Lexical: [score]\n- Grammar: [score]\n- Overall: [score]\n\nFeedback: [brief feedback]",
    "task2_template": "Grade this Task 2 essay:\n- Task Response: [score]\n- Coherence: [score]\n- Lexical: [score]\n- Grammar: [score]\n- Overall: [score]\n\nFeedback: [brief feedback]"
  }
}
```

### Для разных уровней строгости

#### Строгая оценка (для подготовки к реальному экзамену)

```json
{
  "neural_network": {
    "temperature": 0.15,
    "max_tokens": 900
  },
  "prompts": {
    "task1_system": "You are a strict IELTS examiner. Use the official band descriptors and be very critical in your assessment. Do not give high scores easily.",
    "task2_system": "You are a strict IELTS examiner. Focus on task response and penalize any deviation from the task requirements.",
    "task1_template": "Provide a strict evaluation of this Task 1 essay. Be critical and identify all weaknesses. Use the official IELTS band descriptors and provide specific examples of errors.",
    "task2_template": "Provide a strict evaluation of this Task 2 essay. Focus on task response and penalize any lack of development or coherence. Be very specific about what needs improvement."
  }
}
```

#### Обучающая оценка (для студентов)

```json
{
  "neural_network": {
    "temperature": 0.5,
    "max_tokens": 1200
  },
  "prompts": {
    "task1_system": "You are a supportive IELTS tutor. Provide encouraging but honest feedback. Focus on what the student did well and how they can improve.",
    "task2_system": "You are a supportive IELTS tutor. Provide detailed, constructive feedback that will help the student improve their writing skills.",
    "task1_template": "Evaluate this Task 1 essay with a focus on learning:\n1. What did the student do well?\n2. What are the main areas for improvement?\n3. Provide specific examples and suggestions\n4. Give a clear action plan for improvement\n\nKeep the tone encouraging but honest.",
    "task2_template": "Evaluate this Task 2 essay with a focus on learning:\n1. Assess the quality of the argument\n2. Identify specific areas for improvement\n3. Provide examples of how to improve\n4. Give practical tips for next time\n\nUse an encouraging tone."
  }
}
```

## Темы и визуальные настройки

### Темная тема (для вечерней работы)

```json
{
  "ui": {
    "theme": "dark",
    "font_size": "large",
    "animations": true
  }
}
```

### Светлая тема (для дневной работы)

```json
{
  "ui": {
    "theme": "light",
    "font_size": "medium",
    "animations": true
  }
}
```

### Минималистичная тема (для концентрации)

```json
{
  "ui": {
    "theme": "light",
    "font_size": "medium",
    "animations": false
  }
}
```

## Примеры промптов для разных ситуаций

### Для Academic Writing Task 1

```json
{
  "task1_system": "You are an IELTS Academic Writing Task 1 examiner. Evaluate the essay based on the following criteria:\n\n1. Task Achievement: How well does the essay summarize the visual information?\n2. Coherence and Cohesion: How well is the information organized and connected?\n3. Lexical Resource: How appropriate and varied is the vocabulary?\n4. Grammatical Range and Accuracy: How accurate and varied are the grammatical structures?\n\nUse the official IELTS band descriptors and provide specific, actionable feedback.",
  "task1_template": "Please evaluate this Academic Task 1 essay:\n\n**Task Achievement** (0-9): [score]\n- Did the student identify key features?\n- Was the overview clear and accurate?\n- Were significant details included?\n\n**Coherence and Cohesion** (0-9): [score]\n- Was the information logically organized?\n- Were linking words used appropriately?\n- Was there good paragraphing?\n\n**Lexical Resource** (0-9): [score]\n- Was vocabulary appropriate for academic writing?\n- Was there good range and accuracy?\n- Were there any spelling errors?\n\n**Grammatical Range and Accuracy** (0-9): [score]\n- Was grammar accurate?\n- Was there good range of structures?\n- Were complex sentences used appropriately?\n\n**Overall Band Score**: [score]\n\n**Specific Feedback**:\n- Strengths:\n- Areas for improvement:\n- Suggestions for next time:"
}
```

### Для General Training Task 1

```json
{
  "task1_system": "You are an IELTS General Training Writing Task 1 examiner. Evaluate the letter based on the following criteria:\n\n1. Task Achievement: How well does the letter address the task requirements?\n2. Coherence and Cohesion: How well is the letter organized and connected?\n3. Lexical Resource: How appropriate and varied is the vocabulary?\n4. Grammatical Range and Accuracy: How accurate and varied are the grammatical structures?\n\nConsider the tone, format, and purpose of the letter. Use the official IELTS band descriptors.",
  "task1_template": "Please evaluate this General Training Task 1 letter:\n\n**Task Achievement** (0-9): [score]\n- Did the student address all parts of the task?\n- Was the purpose of the letter clear?\n- Was the tone appropriate?\n- Were all bullet points covered?\n\n**Coherence and Cohesion** (0-9): [score]\n- Was the letter logically organized?\n- Were linking words used appropriately?\n- Was there good paragraphing?\n\n**Lexical Resource** (0-9): [score]\n- Was vocabulary appropriate for the context?\n- Was there good range and accuracy?\n- Were there any spelling errors?\n\n**Grammatical Range and Accuracy** (0-9): [score]\n- Was grammar accurate?\n- Was there good range of structures?\n- Were complex sentences used appropriately?\n\n**Overall Band Score**: [score]\n\n**Specific Feedback**:\n- Strengths:\n- Areas for improvement:\n- Suggestions for next time:"
}
```

### Для Writing Task 2

```json
{
  "task2_system": "You are an IELTS Writing Task 2 examiner. Evaluate the essay based on the following criteria:\n\n1. Task Response: How well does the essay address the task and develop ideas?\n2. Coherence and Cohesion: How well is the essay organized and connected?\n3. Lexical Resource: How appropriate and varied is the vocabulary?\n4. Grammatical Range and Accuracy: How accurate and varied are the grammatical structures?\n\nUse the official IELTS band descriptors and provide specific, actionable feedback.",
  "task2_template": "Please evaluate this Task 2 essay:\n\n**Task Response** (0-9): [score]\n- Did the student address all parts of the task?\n- Were ideas fully developed?\n- Was there a clear position throughout?\n- Were relevant examples provided?\n\n**Coherence and Cohesion** (0-9): [score]\n- Was the essay logically organized?\n- Were linking words used appropriately?\n- Was there good paragraphing?\n- Were ideas connected clearly?\n\n**Lexical Resource** (0-9): [score]\n- Was vocabulary appropriate for academic writing?\n- Was there good range and accuracy?\n- Were there any spelling errors?\n- Was word choice precise?\n\n**Grammatical Range and Accuracy** (0-9): [score]\n- Was grammar accurate?\n- Was there good range of structures?\n- Were complex sentences used appropriately?\n- Were there any punctuation errors?\n\n**Overall Band Score**: [score]\n\n**Specific Feedback**:\n- Strengths:\n- Areas for improvement:\n- Suggestions for next time:"
}
```

## Практические примеры использования

### Пример 1: Настройка под конкретную модель

```bash
# Для модели Llama 2 70B
{
  "neural_network": {
    "model": "llama-2-70b",
    "temperature": 0.3,
    "max_tokens": 1200,
    "timeout": 300,
    "lm_studio_url": "http://localhost:1234"
  }
}
```

### Пример 2: Настройка для быстрой оценки

```bash
# Для быстрой обработки большого количества работ
{
  "neural_network": {
    "temperature": 0.2,
    "max_tokens": 500,
    "timeout": 120
  },
  "prompts": {
    "task1_template": "Quick assessment: TA:[0-9] CC:[0-9] LR:[0-9] GRA:[0-9] Overall:[0-9] Feedback:[2-3 sentences]",
    "task2_template": "Quick assessment: TR:[0-9] CC:[0-9] LR:[0-9] GRA:[0-9] Overall:[0-9] Feedback:[2-3 sentences]"
  }
}
```

### Пример 3: Настройка для детального анализа

```bash
# Для подробного анализа отдельных работ
{
  "neural_network": {
    "temperature": 0.6,
    "max_tokens": 1500,
    "timeout": 300
  },
  "prompts": {
    "task1_template": "Provide a very detailed analysis of this Task 1 essay. Include:\n1. Line-by-line feedback\n2. Specific examples of good and poor writing\n3. Detailed suggestions for each criterion\n4. A breakdown of the scoring rationale\n5. Specific exercises to improve",
    "task2_template": "Provide a very detailed analysis of this Task 2 essay. Include:\n1. Line-by-line feedback\n2. Specific examples of good and poor writing\n3. Detailed suggestions for each criterion\n4. A breakdown of the scoring rationale\n5. Specific exercises to improve"
  }
}
```

## Советы по настройке

### 1. Температура (Temperature)

- **0.1-0.3**: Консервативные, предсказуемые ответы
- **0.4-0.6**: Баланс между креативностью и предсказуемостью
- **0.7-1.0**: Креативные, но менее предсказуемые ответы
- **1.0+**: Очень креативные, но потенциально менее точные

### 2. Максимальные токены (Max Tokens)

- **500-700**: Краткие, по делу ответы
- **800-1000**: Сбалансированные ответы
- **1200+**: Подробные, детализированные ответы

### 3. Таймаут (Timeout)

- **60-120 сек**: Для малых моделей (7B-13B)
- **180-240 сек**: Для средних моделей (30B-40B)
- **300+ сек**: Для больших моделей (70B+)

### 4. Промпты

- **Будьте конкретны**: Чем конкретнее промпт, тем точнее ответ
- **Используйте структуру**: Четкая структура промпта = четкая структура ответа
- **Тестируйте**: Экспериментируйте с разными формулировками
- **Адаптируйте**: Подстраивайте промпты под конкретную модель

## Типичные проблемы и решения

### Проблема: Модель дает слишком высокие баллы

**Решение**:
```json
{
  "prompts": {
    "task1_system": "You are a strict IELTS examiner. Be very critical and do not give high scores easily. Use the official band descriptors strictly.",
    "task2_system": "You are a strict IELTS examiner. Be very critical and do not give high scores easily. Use the official band descriptors strictly."
  }
}
```

### Проблема: Модель дает слишком краткие ответы

**Решение**:
```json
{
  "neural_network": {
    "max_tokens": 1200
  },
  "prompts": {
    "task1_template": "Provide a very detailed evaluation. Include specific examples, detailed explanations, and comprehensive feedback for each criterion.",
    "task2_template": "Provide a very detailed evaluation. Include specific examples, detailed explanations, and comprehensive feedback for each criterion."
  }
}
```

### Проблема: Модель не следует формату

**Решение**:
```json
{
  "prompts": {
    "task1_template": "Format your response exactly as follows:\n1. Task Achievement: [score]\n2. Coherence: [score]\n3. Lexical: [score]\n4. Grammar: [score]\n5. Overall: [score]\n6. Feedback: [detailed feedback]",
    "task2_template": "Format your response exactly as follows:\n1. Task Response: [score]\n2. Coherence: [score]\n3. Lexical: [score]\n4. Grammar: [score]\n5. Overall: [score]\n6. Feedback: [detailed feedback]"
  }
}
```

---

**Важно**: Все настройки нужно тестировать с вашей конкретной моделью, так как разные модели могут по-разному реагировать на одни и те же параметры.