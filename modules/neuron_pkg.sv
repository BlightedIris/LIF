`ifndef NEURON_PACKAGE_SV
`define NEURON_PACKAGE_SV

package neuron_pkg;
    typedef struct packed {
        int weight_count;
        int inhibition_count;
        int bias;
        int threshold;
        int gate; 
        int decay;
        int refractory_period;
        synapse_pkg::synapse_t synapses;
        synapse_pkg::synapse_t inhibitions;
    } neuron_t;
endpackage

`endif
