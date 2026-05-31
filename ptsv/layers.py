from pathlib import Path
from scripts.network import Network
from .classes.template_params import TemplateParams
from .utils import get_layer_neurons, get_neuron_data

def generate_input_layer_file(layers_dir: Path, model: Network, parameters: TemplateParams):
    parameters.params = {"N_NEURONS" : model.fc_layers[0].in_features, "INPUT_RANGE" : 255}
    file_path = layers_dir / Path(layers_dir.parent.stem + "_input_layer.sv")

    return parameters.render_template(file_path)

def generate_output_layer_file(layers_dir: Path, model: Network, parameters: TemplateParams):
    file_path = layers_dir / Path(layers_dir.parent.stem + "_output_layer.sv")
    neurons = get_layer_neurons(model=model, layer=-1)
    parameters.params = {
        "N_NEURONS" : len(neurons),
        "PREV_LAYER_OUTPUTS" : len(get_layer_neurons(model=model, layer=-2)),
        "IN_CONNECTION_DATA" : get_neuron_data(neurons=neurons)
    }
    return parameters.render_template(file_path)
        
def generate_layer_files(layers_dir: Path, model: Network, parameters: TemplateParams):
    neurons = []
    template_file = parameters.template_file
    for j in range(len(model.lif_layers[:-1])):
        neurons = get_layer_neurons(model=model, layer=j)
        file_path = layers_dir / Path(layers_dir.parent.stem + "_layer_"+str(j)+".sv")

        parameters = TemplateParams(
            template_file=template_file,
            params={
                "N_NEURONS" : len(neurons),
                "PREV_LAYER_OUTPUTS" : model.fc_layers[j].in_features,
                "IN_CONNECTION_DATA": get_neuron_data(neurons=neurons)
            }
        )
        
        parameters.render_template(file_path)