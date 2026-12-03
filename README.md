This is an elevator simulator I am designing in python

First generate some synthetic data

python generate_requests.py --passengers 100 --floors 20 --duration 100 --seed 42 --output data/requests.csv

Next run the simulator

python simulation.py --input data/requests.csv --elevators 4 --floors 52 --capacity 8 --output data/elevator_positions.csv
