def filter_fasta(input_file, output_file):
    keep_species = ["Homo sapiens", "Ovis aries", "Sus scrofa"]
    with open(input_file, 'r') as infile, open(output_file, 'w') as outfile:
        write_entry = False
        for line in infile:
            if line.startswith('>'):
                write_entry = any(species in line for species in keep_species)
            if write_entry:
                outfile.write(line)

if __name__ == "__main__":
    input_file = "0602_Universal_Contaminants.fasta"
    output_file = "filtered_contaminants.fasta"
    filter_fasta(input_file, output_file)