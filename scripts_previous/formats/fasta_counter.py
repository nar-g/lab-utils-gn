def count_fasta_entries(file_name):
    try:
        with open(file_name, 'r') as file:
            content = file.read()
            count = content.count('>')
            print(f"Number of entries is {count}")
    except FileNotFoundError:
        print(f"The file {file_name} does not exist.")
    except Exception as e:
        print(f"An error occurred: {e}")

if __name__ == "__main__":
    file_name = input("Enter the name of the .fasta file: ")
    count_fasta_entries(file_name)