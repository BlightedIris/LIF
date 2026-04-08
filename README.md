# LIF

This repo serves to hold all the sv to describe the behaviour of a neuron using the LIF model.

# Algorythm
The algorythm is:

$f(n) = f(n-1) - f(n-1)/2^D$

Where `D` represents the decay time. Larger decay times allow for higher resolution curves but also take a lot longer to
return to baseline. This formula allows us to easily calculate the value it stabilises to. The value it stabilises to
in an integer only system is: $2^D -1$.

![curve](images/curve.png)