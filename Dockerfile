FROM python:3.12-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV SITESAFE_DATA=/data
VOLUME /data
EXPOSE 5000
CMD ["gunicorn","-w","2","-b","0.0.0.0:5000","app:create_app()"]
