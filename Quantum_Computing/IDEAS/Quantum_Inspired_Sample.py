import numpy as np
import time

"""
QUANTUM-INSPIRED BRIDGE: SIMULATED ANNEALING (ISING MODEL)
This is a 'drop of water' sample showing how we use quantum logic 
(minimizing energy states) on classical hardware to solve optimization.
"""

def quantum_inspired_optimization(nodes=10):
    # 1. THE PROBLEM: A random weight matrix (representing a neural network layer)
    # We want to find the 'Ground State' (lowest energy/optimal configuration)
    weights = np.random.uniform(-1, 1, (nodes, nodes))
    weights = (weights + weights.T) / 2  # Symmetric matrix
    
    # 2. THE QUANTUM LOGIC: Spins (+1 or -1) instead of classical bits (0 or 1)
    spins = np.random.choice([-1, 1], size=nodes)
    
    def calculate_energy(current_spins):
        # Energy function: E = -sum(W_ij * s_i * s_j)
        return -0.5 * np.dot(current_spins, np.dot(weights, current_spins))

    print(f"Initial State Energy: {calculate_energy(spins):.4f}")

    # 3. THE SIMULATION: 'Simulated Annealing'
    # Mirrors quantum tunneling by allowing 'jumps' to higher states to avoid local minima
    temperature = 1.0
    cooling_rate = 0.995
    
    start_time = time.time()
    for i in range(1000):
        # Pick a random qubit to flip
        idx = np.random.randint(0, nodes)
        old_energy = calculate_energy(spins)
        
        spins[idx] *= -1
        new_energy = calculate_energy(spins)
        
        # If the new state is worse, maybe flip back (Thermal Fluctuations)
        if new_energy > old_energy:
            # Quantum-inspired probability of accepting a 'bad' move to escape local minima
            if np.random.rand() > np.exp((old_energy - new_energy) / temperature):
                spins[idx] *= -1
        
        temperature *= cooling_rate

    end_time = time.time()
    print(f"Final Optimized Energy: {calculate_energy(spins):.4f}")
    print(f"Inference Time: {(end_time - start_time)*1000:.2f}ms")
    return spins

if __name__ == "__main__":
    print("--- Starting Quantum-Inspired 'Petri Dish' Sample ---")
    result = quantum_inspired_optimization(nodes=12)
    print(f"Final Optimized Spin Configuration (The 'Gist'): {result}")
