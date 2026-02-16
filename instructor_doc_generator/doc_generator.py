from pydantic import BaseModel, Field
from typing import List, Literal, Optional
import inspect
import re

class Parameter(BaseModel):
    name: str
    type_hint: Optional[str] = None
    default_value: Optional[str] = None
    description: str

class ReturnInfo(BaseModel):
    type_hint: Optional[str] = None
    description: str

class ExceptionInfo(BaseModel):
    exception_type: str
    condition: str
    description: str

class ExampleUsage(BaseModel):
    code: str
    explanation: str

class FunctionDocumentation(BaseModel):
    function_name: str
    signature: str
    description: str
    parameters: List[Parameter]
    return_info: ReturnInfo
    exceptions: List[ExceptionInfo]
    examples: List[ExampleUsage]
    complexity: Literal["O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n²)", "O(2^n)", "unknown"]
    edge_cases: List[str]
    dependencies: List[str]

def extract_type_hints(func) -> dict:
    """Extract type hints from function signature"""
    try:
        sig = inspect.signature(func)
        hints = {}
        for param_name, param in sig.parameters.items():
            if param.annotation != inspect.Parameter.empty:
                hints[param_name] = str(param.annotation).replace("<class '", "").replace("'>", "")
        if sig.return_annotation != inspect.Signature.empty:
            hints['return'] = str(sig.return_annotation).replace("<class '", "").replace("'>", "")
        return hints
    except:
        return {}

def extract_function_calls(source_code: str) -> List[str]:
    """Extract function/library calls from source code"""
    dependencies = set()
    
    import_pattern = r'(?:from|import)\s+([\w.]+)'
    imports = re.findall(import_pattern, source_code)
    dependencies.update(imports)
    
    function_call_pattern = r'(\w+)\s*\('
    calls = re.findall(function_call_pattern, source_code)
    
    builtin_functions = {'print', 'len', 'range', 'str', 'int', 'float', 'list', 'dict', 'set', 'tuple'}
    dependencies.update([call for call in calls if call not in builtin_functions and not call.startswith('_')])
    
    return sorted(list(dependencies))[:10]

def analyze_complexity(source_code: str) -> str:
    """Analyze time complexity based on code patterns"""
    if 'for' not in source_code and 'while' not in source_code:
        return "O(1)"
    
    nested_loops = source_code.count('for') + source_code.count('while')
    if 'for' in source_code and 'for' in source_code[source_code.find('for')+3:]:
        if nested_loops >= 2:
            return "O(n²)"
    
    if 'sorted(' in source_code or '.sort(' in source_code:
        return "O(n log n)"
    
    if any(keyword in source_code for keyword in ['for', 'while', 'map', 'filter']):
        return "O(n)"
    
    if '**' in source_code or 'pow(' in source_code:
        return "O(2^n)"
    
    return "unknown"

def detect_exceptions(source_code: str) -> List[ExceptionInfo]:
    """Detect potential exceptions from code"""
    exceptions = []
    
    if 'raise' in source_code:
        raise_pattern = r'raise\s+(\w+)\('
        raised = re.findall(raise_pattern, source_code)
        for exc in raised:
            exceptions.append(ExceptionInfo(
                exception_type=exc,
                condition="Explicitly raised in function",
                description=f"Function raises {exc} under certain conditions"
            ))
    
    if '/' in source_code and 'ZeroDivisionError' not in [e.exception_type for e in exceptions]:
        exceptions.append(ExceptionInfo(
            exception_type="ZeroDivisionError",
            condition="Division operation present",
            description="May occur if denominator is zero"
        ))
    
    if '[' in source_code or 'index' in source_code.lower():
        exceptions.append(ExceptionInfo(
            exception_type="IndexError",
            condition="List/array indexing present",
            description="May occur if index is out of range"
        ))
    
    if 'int(' in source_code or 'float(' in source_code:
        exceptions.append(ExceptionInfo(
            exception_type="ValueError",
            condition="Type conversion present",
            description="May occur if input cannot be converted"
        ))
    
    return exceptions[:5]

def identify_edge_cases(source_code: str, params: List[str]) -> List[str]:
    """Identify potential edge cases"""
    edge_cases = []
    
    if any('len(' in source_code for p in params):
        edge_cases.append("Empty collection (length = 0)")
    
    if any(p in ['list', 'array', 'items'] for p in params):
        edge_cases.append("Single element collection")
        edge_cases.append("Very large collection (performance)")
    
    if any(p in ['number', 'value', 'n', 'x'] for p in params):
        edge_cases.append("Negative numbers")
        edge_cases.append("Zero value")
    
    if any(p in ['string', 'text', 'str'] for p in params):
        edge_cases.append("Empty string")
        edge_cases.append("String with special characters")
    
    if 'None' in source_code or 'null' in source_code:
        edge_cases.append("None/null values")
    
    return edge_cases[:6]

def generate_examples(func_name: str, params: List[Parameter], return_type: Optional[str]) -> List[ExampleUsage]:
    """Generate example usage based on function signature"""
    examples = []
    
    if not params:
        examples.append(ExampleUsage(
            code=f"result = {func_name}()",
            explanation="Basic usage with no parameters"
        ))
    elif len(params) == 1:
        param = params[0]
        if 'list' in param.name.lower() or 'array' in param.name.lower():
            examples.append(ExampleUsage(
                code=f"result = {func_name}([1, 2, 3, 4, 5])",
                explanation=f"Process a list of integers"
            ))
        elif 'str' in param.name.lower() or 'text' in param.name.lower():
            examples.append(ExampleUsage(
                code=f"result = {func_name}('example text')",
                explanation=f"Process a string input"
            ))
        else:
            examples.append(ExampleUsage(
                code=f"result = {func_name}(42)",
                explanation=f"Basic usage with sample value"
            ))
    else:
        param_values = []
        for param in params[:3]:
            if 'str' in str(param.type_hint).lower():
                param_values.append(f"'{param.name}_value'")
            elif 'int' in str(param.type_hint).lower():
                param_values.append("10")
            elif 'bool' in str(param.type_hint).lower():
                param_values.append("True")
            else:
                param_values.append(f"sample_{param.name}")
        
        examples.append(ExampleUsage(
            code=f"result = {func_name}({', '.join(param_values)})",
            explanation="Usage with multiple parameters"
        ))
    
    if len(params) > 0 and any(p.default_value for p in params):
        examples.append(ExampleUsage(
            code=f"result = {func_name}({params[0].name}={params[0].name}_value)",
            explanation="Using named parameters for clarity"
        ))
    
    return examples

def document_function(func) -> FunctionDocumentation:
    """Generate comprehensive documentation for a function"""
    
    func_name = func.__name__
    source_code = inspect.getsource(func)
    
    sig = inspect.signature(func)
    signature = f"{func_name}{sig}"
    
    type_hints = extract_type_hints(func)
    
    parameters = []
    for param_name, param in sig.parameters.items():
        if param_name == 'self':
            continue
        
        param_type = type_hints.get(param_name, "Any")
        default_val = str(param.default) if param.default != inspect.Parameter.empty else None
        
        description = f"Parameter {param_name}"
        if 'list' in param_name.lower():
            description = f"List or collection of items"
        elif 'str' in param_name.lower() or 'text' in param_name.lower():
            description = f"String input"
        elif 'num' in param_name.lower() or param_name in ['n', 'x', 'value']:
            description = f"Numerical value"
        
        parameters.append(Parameter(
            name=param_name,
            type_hint=param_type,
            default_value=default_val,
            description=description
        ))
    
    return_type = type_hints.get('return', 'None')
    return_description = "Function return value"
    if return_type != 'None':
        if 'list' in return_type.lower():
            return_description = "Returns a list of results"
        elif 'dict' in return_type.lower():
            return_description = "Returns a dictionary"
        elif 'bool' in return_type.lower():
            return_description = "Returns True or False"
        elif 'str' in return_type.lower():
            return_description = "Returns a string"
        elif 'int' in return_type.lower() or 'float' in return_type.lower():
            return_description = "Returns a numerical value"
    
    docstring = inspect.getdoc(func) or f"Function to {func_name.replace('_', ' ')}"
    
    return FunctionDocumentation(
        function_name=func_name,
        signature=signature,
        description=docstring,
        parameters=parameters,
        return_info=ReturnInfo(
            type_hint=return_type,
            description=return_description
        ),
        exceptions=detect_exceptions(source_code),
        examples=generate_examples(func_name, parameters, return_type),
        complexity=analyze_complexity(source_code),
        edge_cases=identify_edge_cases(source_code, [p.name for p in parameters]),
        dependencies=extract_function_calls(source_code)
    )

def format_documentation(doc: FunctionDocumentation) -> str:
    """Format documentation in a readable way"""
    
    output = []
    output.append(f"\n{'='*70}")
    output.append(f"FUNCTION: {doc.function_name}")
    output.append(f"{'='*70}")
    output.append(f"\nSignature: {doc.signature}")
    output.append(f"\nDescription: {doc.description}")
    output.append(f"Complexity: {doc.complexity}")
    
    if doc.parameters:
        output.append(f"\nParameters:")
        for param in doc.parameters:
            default_str = f" = {param.default_value}" if param.default_value else ""
            output.append(f"  • {param.name}: {param.type_hint}{default_str}")
            output.append(f"    {param.description}")
    
    output.append(f"\nReturns:")
    output.append(f"  Type: {doc.return_info.type_hint}")
    output.append(f"  {doc.return_info.description}")
    
    if doc.exceptions:
        output.append(f"\nPotential Exceptions:")
        for exc in doc.exceptions:
            output.append(f"  • {exc.exception_type}: {exc.description}")
    
    if doc.edge_cases:
        output.append(f"\nEdge Cases to Consider:")
        for case in doc.edge_cases:
            output.append(f"  • {case}")
    
    if doc.examples:
        output.append(f"\nExample Usage:")
        for i, example in enumerate(doc.examples, 1):
            output.append(f"  Example {i}:")
            output.append(f"    {example.code}")
            output.append(f"    # {example.explanation}")
    
    if doc.dependencies:
        output.append(f"\nDependencies/Imports:")
        output.append(f"  {', '.join(doc.dependencies)}")
    
    return "\n".join(output)

def sample_function_1(numbers: List[int], threshold: int = 10) -> List[int]:
    """Filter numbers greater than threshold"""
    result = []
    for num in numbers:
        if num > threshold:
            result.append(num)
    return result

def sample_function_2(text: str, char: str) -> int:
    """Count occurrences of a character in text"""
    count = 0
    for c in text:
        if c == char:
            count += 1
    return count

def sample_function_3(matrix: List[List[int]]) -> int:
    """Calculate sum of all elements in a 2D matrix"""
    total = 0
    for row in matrix:
        for value in row:
            total += value
    return total

def sample_function_4(dividend: int, divisor: int) -> float:
    """Perform division with error handling"""
    if divisor == 0:
        raise ValueError("Divisor cannot be zero")
    return dividend / divisor

def main():
    print("\n💻 CODE DOCUMENTATION GENERATOR")
    print("="*70)
    print("Analyzing sample functions and generating documentation...\n")
    
    sample_functions = [
        sample_function_1,
        sample_function_2,
        sample_function_3,
        sample_function_4
    ]
    
    for func in sample_functions:
        doc = document_function(func)
        formatted = format_documentation(doc)
        print(formatted)
        print("\n" + "="*70)
    
    print("\n✅ Documentation generation complete!\n")

if __name__ == "__main__":
    main()