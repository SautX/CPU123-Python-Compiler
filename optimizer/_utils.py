def rebuild_instruction(instruction, **changes):
    """Create a replacement while preserving existing metadata."""

    values = {
        "opcode": instruction.opcode,
        "dest": instruction.dest,
        "args": instruction.args,
        "target": instruction.target,
        "result_type": instruction.result_type,
        "line": instruction.line,
        "metadata": instruction.metadata.copy(),
    }

    values.update(changes)

    return IRInstruction(**values)


def resolve_operand(operand, environment):
    """Resolve chained constant and copy substitutions."""

    visited = set()
    current = operand

    while current in environment:

        if current in visited:
            break

        visited.add(current)
        current = environment[current]

    return current