FROM python

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTNOUNBUFFERED=1

WORKDIR /code
COPY requirements.txt /code/
RUN pip install -r requirements.txt
COPY . /code/