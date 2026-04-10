import torch
import norse.torch as norse

_ = torch.manual_seed(0)

data = torch.randn(5)

network = torch.nn.Sequential(torch.nn.Linear(5,1), torch.nn.ReLU())

print(network(data))
