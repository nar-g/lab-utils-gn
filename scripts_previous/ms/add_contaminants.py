def add_contaminants(input_file, contaminants_file='0602_Universal_Contaminants.fasta'):
    # Read the input file
    with open(input_file, 'r') as infile:
        input_data = infile.read()
    
    # Read the contaminants file
    with open(contaminants_file, 'r') as contfile:
        contaminants_data = contfile.read()
    
    # Create the output file name
    output_file = input_file.replace('.fasta', '_wCont.fasta')
    
    # Write the combined data to the output file
    with open(output_file, 'w') as outfile:
        outfile.write(input_data)
        outfile.write('\n')
        outfile.write(contaminants_data)
    
    print(f"Combined file created: {output_file}")

if __name__ == "__main__":
    input_file = "UP000005640_9606.fasta"
    add_contaminants(input_file)