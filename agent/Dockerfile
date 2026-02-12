FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose the default AgentCore port
EXPOSE 8080

# Run the agent
CMD ["python", "agent.py"]
