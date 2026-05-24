`ifndef NEURON_PACKAGE_SV
`define NEURON_PACKAGE_SV

package neuron_pkg;
    parameter int B_DEPTH = 16;

    typedef struct packed {
        int bias;
        int threshold;
        int gate; 
        int decay;
        int refractory_period;
    } neuron_t;
endpackage

`endif 