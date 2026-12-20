# Trust-Aware AI Agent Builder with Lightweight Self-Verification

### Building AI agents that reason about risk, verify decisions, and maintain human oversight.

## Overview

Trust-Aware AI Agent Builder is an AI-powered application designed to enable users to create and execute intelligent agents through natural-language instructions while incorporating lightweight self-verification, risk-aware decision-making, and human-in-the-loop oversight.

Unlike conventional automation systems that execute instructions without sufficient consideration of potential risks, this project introduces a trust-aware execution approach that evaluates decisions before actions are performed.

The system aims to improve the reliability, transparency, and accountability of AI-driven automation.

## Problem Statement

As AI agents become increasingly capable of performing autonomous tasks, concerns surrounding unreliable outputs, unintended actions, and insufficient human oversight become more significant.

Many automation systems lack adequate mechanisms for evaluating the risks associated with their decisions before execution.

This project addresses these challenges by introducing a lightweight trust-aware framework that evaluates agent decisions, identifies potentially risky operations, and requests human approval when necessary.

## Key Features

- **Natural Language Agent Creation:** Allows users to describe desired agent behaviour using natural-language instructions.
- **AI-Powered Instruction Processing:** Uses a locally running language model to interpret user instructions.
- **Risk-Aware Decision Engine:** Evaluates proposed actions and classifies decisions based on risk and uncertainty.
- **Lightweight Self-Verification:** Introduces verification mechanisms before executing proposed actions.
- **Human-in-the-Loop Oversight:** Routes high-risk or uncertain decisions for human review and approval.
- **Decision Logging:** Maintains records of agent decisions and execution outcomes using SQLite.
- **Local AI Processing:** Integrates Ollama and Qwen 2.5 (3B) for local language-model inference.

## System Architecture

The application follows a modular architecture consisting of the following components:

1. **User Interface:** Provides the interface for submitting natural-language instructions.
2. **AI Instruction Parser:** Processes and interprets user instructions using a locally hosted language model.
3. **Decision Engine:** Evaluates proposed actions and determines their execution pathway.
4. **Self-Verification Layer:** Performs lightweight checks on decisions before execution.
5. **Risk Classification:** Identifies decisions that require additional scrutiny.
6. **Human Oversight Module:** Allows users to review and approve or reject pending actions.
7. **Execution Layer:** Executes approved actions through the appropriate tools.
8. **Logging and Persistence:** Stores decision records and relevant execution information in SQLite.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Flask |
| Frontend | HTML, CSS, JavaScript |
| Language Model | Qwen 2.5 (3B) |
| Local AI Runtime | Ollama |
| Database | SQLite |
| Templating | Jinja2 |
| API Integration | Gmail API |
| Authentication | OAuth 2.0 |

## How It Works

The system follows a structured decision-making workflow:

1. A user submits an instruction describing the task they want an AI agent to perform.
2. The language model interprets the instruction.
3. The decision engine evaluates the proposed action.
4. The system applies its verification and risk-assessment mechanisms.
5. Low-risk decisions can proceed through the execution pathway.
6. High-risk or uncertain decisions are routed to a human reviewer.
7. The reviewer can approve or reject the pending action.
8. Decisions and relevant outcomes are recorded for transparency and traceability.

## Human-in-the-Loop Oversight

A central component of this project is its human oversight mechanism.

Rather than allowing every proposed action to execute autonomously, the system introduces a review process for decisions requiring additional confidence or authorization.

This approach is intended to balance AI autonomy with human accountability.

## Project Objectives

- Develop a natural-language interface for creating AI agents.
- Introduce lightweight verification into AI-driven decision-making.
- Implement risk-aware action classification.
- Reduce unintended autonomous execution through human oversight.
- Improve transparency through structured decision logging.
- Explore practical approaches to building more trustworthy AI agent systems.

## Installation and Setup

### Prerequisites

- Python 3.x
- Ollama
- Git
- Qwen 2.5 (3B) model

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd YOUR_PROJECT_FOLDER
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

Windows:
```bash
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up the local language model

Install Ollama and pull the model:

```bash
ollama pull qwen2.5:3b
```

Ensure the Ollama service is running.

### 5. Run the application

Use the application's configured Flask entry point to start the server.

```bash
python app.py
```

Open the local address displayed by Flask in your browser.

*Note: Adjust the startup command if your main application
