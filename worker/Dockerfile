FROM nyc311/blender:3.6-latest

USER root

# Install python and pip if not present (blender usually has its own bundled python)
# The nyc311/blender image is based on ubuntu/debian usually.
RUN apt-get update && apt-get install -y python3-pip git

WORKDIR /app

# Install dependencies into system python (used for the worker process)
# Note: Blender has its OWN python. The worker process runs in system python (handling redis), 
# and SPAWNS blender which uses internal python. 
# We might need deps in system python only.
COPY worker/requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy repo
COPY . .

# Set env
ENV PYTHONPATH=/app
ENV BLENDER_EXECUTABLE=/usr/bin/blender

# Run worker
CMD ["python3", "worker/worker.py"]
