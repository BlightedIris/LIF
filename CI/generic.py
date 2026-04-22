import inspect

def foo(x, y):
    return x + y

def bar(name: str):
    print(f"Hello {name}")

def dispatch(func_name: str, **kwargs):
    # Get all functions defined in this module
    current_module = inspect.getmodule(dispatch)
    members = dict(inspect.getmembers(current_module, inspect.isfunction))

    if func_name not in members:
        raise ValueError(f"No function named '{func_name}'")

    func = members[func_name]

    # Validate kwargs match the function's signature
    sig = inspect.signature(func)
    bound = sig.bind(**kwargs)  # raises TypeError if args don't match
    bound.apply_defaults()

    return func(*bound.args, **bound.kwargs)

dispatch("foo", x=1, y=2)   # 3
dispatch("bar", name="Ricardo")  # Hello Ricardo