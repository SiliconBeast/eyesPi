#!/bin/bash
cd ~/EyesPi
source ~/eyespi-env/bin/activate
export $(cat .env | grep -v '^#' | xargs)
python3 main.py
