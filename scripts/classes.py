from enum import Enum

class ConnectionTypes(Enum): 
    fc      = 0 # Fully Connected
    sprse_r = 1 # Sparse Random
    sprse_d = 2 # Sparse Diagonal
    sprse_s = 3 # Sparse Spaced

