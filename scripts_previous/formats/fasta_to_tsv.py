import os

def fasta_to_tsv(input_file):
    output_file = os.path.splitext(input_file)[0] + ".tsv"
    
    with open(input_file, 'r') as fasta, open(output_file, 'w') as tsv:
        headers = []
        sequences = []
        current_sequence = []
        
        for line in fasta:
            line = line.strip()
            if line.startswith(">"):
                if current_sequence:
                    sequences.append("".join(current_sequence))
                    current_sequence = []
                headers.append(line[1:].split("|"))
            else:
                current_sequence.append(line)
        
        if current_sequence:
            sequences.append("".join(current_sequence))
        
        # Determine the maximum number of columns
        max_columns = max(len(header) for header in headers)
        
        # Write column headers
        column_names = [f"col{i+1}" for i in range(max_columns + 1)]
        tsv.write("\t".join(column_names) + "\n")
        
        # Write data rows
        for header, sequence in zip(headers, sequences):
            row = header + [sequence]
            row += [""] * (max_columns + 1 - len(row))  # Pad with empty strings if needed
            tsv.write("\t".join(row) + "\n")

# Replace 'xenla_10_1_xenbase.fasta' with your actual file name
fasta_to_tsv('fgcz_4932_UP000002311_yeast_20250325.fasta')