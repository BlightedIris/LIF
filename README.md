# LIF

This repo serves to hold all the sv to describe the behaviour of a neuron using the LIF model.

# Algorithm
The algorithm is:

$f(n) = f(n-1) - f(n-1)/2^D$

Where `D` represents the decay time. Larger decay times allow for higher resolution curves but also take a lot longer to
return to baseline. This formula allows us to easily calculate the value it stabilises to. The value it stabilises to
in an integer only system is: $2^D -1$.

![curve](images/curve.png)

# Parameters
The idea here is that we can create a neuron that has a few parameters we can use for training. The algorithm itself
doesn't allow for a lot of parameters (only the `Decay` parameter), but we can also use things like propagation delays,
scaling factors for the `Decay` parameter (such that for the same amount of time that it takes to decay to zero, the
curve might be different, making the neuron accumulate more or less charge over time on average), etc...

# Scaling
Scaling this will rely on creating input layers and output layers. These layers are simply Neurons connected to a bus.

An input layer is a bunch of neurons looking at a bus, responding to the connections they have available.

An output layer is a bunch of neurons writing to a bus. That way we can chain multiple FPGAs to scale this.