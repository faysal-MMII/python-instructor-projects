import importlib.util
import sys
from doc_generator import document_function, format_documentation

def load_module_from_file(filepath: str):
    """Load a Python module from a file path"""
    spec = importlib.util.spec_from_file_location("custom_module", filepath)
    module = importlib.util.module_from_spec(spec)
    sys.modules["custom_module"] = module
    spec.loader.exec_module(module)
    return module

def main():
    print("\n📝 CUSTOM FUNCTION ANALYZER")
    print("="*70)
    
    filepath = input("Enter path to Python file: ").strip()
    
    try:
        module = load_module_from_file(filepath)
        
        functions = [getattr(module, name) for name in dir(module) 
                    if callable(getattr(module, name)) and not name.startswith('_')]
        
        if not functions:
            print("No functions found in file!")
            return
        
        print(f"\nFound {len(functions)} function(s)\n")
        
        for func in functions:
            try:
                doc = document_function(func)
                formatted = format_documentation(doc)
                print(formatted)
                print("\n" + "="*70)
            except Exception as e:
                print(f"Error documenting {func.__name__}: {e}")
        
        print("\n✅ Analysis complete!\n")
        
    except FileNotFoundError:
        print(f"File not found: {filepath}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()