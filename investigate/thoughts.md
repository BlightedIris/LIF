#### On inhibition
I am thinking about the inhibition on a per neuron basis and thinking it might be a bit overkill.
Perhaps we should start with layerwide inhibition values and that way we only need to track 1 activation and apply it to all neurons in that layer.
In theory if multiple neurons have fired, the only thing it happens is that they stay put for another cycle, but maybe we can bypass that by 
tracking internally their previous state?

I am weary of spending resources on something that gives very little gain. Especially on the output side, inhibition did not prove to substantially alter results.
Whichever the case, we would still be wise to implement things as quickly as possible and as rigourously as possible. It is likely that the layers with inhibition might
actually just use a special kind of neuron, while the ones without might just use the one we have. We still need to update the weight manager to take that into account since it will very quickly grow to become one of our largest modules. We need to make sure we can make it as small as possible.

#### On the input layer
I also think we should design the input layer seperatly using a simplified form of neuron that doesn't consume as many resources.
That way we can at least diminish the impact of the 784 input neurons.

#### On fidelity
I am weary we might see some strange behaviour once we get the network on the FPGA. Truth be told we have done very little to check the accuracy of the module vs python
And we have yet to consider how to:
1. Handle parameter values. A quick inspection to the values the training spat out, proved that a lot of the optimisations are just nonsensical from a biology & implementation
point of view and we should make strides to correct that as soon as possible.
2. Compare the behaviour of python to sv. It would be good to just have a side by side comparison. I.e. for the same values for each parameter, do we get simillar enough behaviours, that we can assume will result in simillar outcomes?

#### On pruning
We are yet to check if there's a better way of pruning the network and its connections. We have already made strides in the sparsity department and everything
seems to be going smoothly there with the circuitry also being able to represent that sort of stuff. The pruning and further optimisations are yet to be
tested/experimented with. I think there will be a lot to gain here, but also a lot to lose. We need to investigate this properly.

#### On testing the chip
We have not yet considered how we will be feeding the data to the network, nor how to get the results in a humanly inteligible way. We need to think about that sooner than later

#### On the hardware
I am very convinced (in complete ignorance) that my hardware will not suffice for this workload. This is important because if it doesn't we cannot test the network. I have made a proposal for what we should get next.