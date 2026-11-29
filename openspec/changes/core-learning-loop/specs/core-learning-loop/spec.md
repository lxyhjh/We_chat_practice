## ADDED Requirements

### Requirement: Anonymous users can complete the core learning loop
The system SHALL allow an anonymous user to submit a text topic, receive an AI-generated quiz, answer the quiz, and generate a review report without requiring login or database persistence.

#### Scenario: User submits a text topic anonymously
- **WHEN** an anonymous user submits a valid text topic
- **THEN** the system creates an out-of-band quiz generation task and returns a task ID

#### Scenario: User completes quiz without login
- **WHEN** a user completes all quiz questions without a login token
- **THEN** the system displays answers and explanations and can generate a review report

### Requirement: Quiz generation is asynchronous
The system SHALL expose asynchronous quiz generation and task status endpoints.

#### Scenario: Task created
- **WHEN** the client calls the async generation endpoint
- **THEN** the system immediately returns a task ID and a pending/running task

#### Scenario: Task completed
- **WHEN** the task status becomes completed
- **THEN** the status response includes a complete quiz result

#### Scenario: Task failed
- **WHEN** quiz generation fails
- **THEN** the task status becomes failed and includes a concise error message

### Requirement: Question output is structurally valid
The system SHALL validate generated quiz data before returning it to the frontend.

#### Scenario: Single-choice or judgment question
- **WHEN** a question type is `single` or `judge`
- **THEN** it has exactly one answer key present in its options

#### Scenario: Multiple-choice question
- **WHEN** a question type is `multiple`
- **THEN** it has at least two answer keys present in its options

#### Scenario: Duplicate question
- **WHEN** generated questions are semantically duplicated
- **THEN** the system rejects or removes the duplicate before returning the quiz

### Requirement: Answer feedback is immediate
The frontend SHALL evaluate submitted answers locally and show feedback immediately.

#### Scenario: Correct answer
- **WHEN** the selected answers exactly match the correct answers
- **THEN** the UI marks the answer correct and shows explanation and XP feedback

#### Scenario: Wrong answer
- **WHEN** the selected answers do not match the correct answers
- **THEN** the UI marks the selected and correct options distinctly and shows explanation

#### Scenario: Submitted question revisited
- **WHEN** a user navigates to a previously submitted question
- **THEN** the UI displays the previous result in read-only mode

### Requirement: Report score is derived from answer records
The system SHALL derive `accuracy` from submitted answer records rather than AI output.

#### Scenario: Mixed answer results
- **WHEN** a quiz contains correct and incorrect answers
- **THEN** accuracy equals rounded correct answer count divided by total answer count

#### Scenario: No answer records
- **WHEN** no answer records are submitted
- **THEN** accuracy is 0 and the report uses the fallback state

### Requirement: Core loop degrades gracefully
Search failure and report-generation failure SHALL not block the core learning experience.

#### Scenario: Web search unavailable
- **WHEN** Tavily is unavailable or disabled
- **THEN** quiz generation continues using the model and user input

#### Scenario: Report model unavailable
- **WHEN** AI report generation fails
- **THEN** the frontend displays a local report based on answer records
