import os

def clearData():
    while(True):
        check = input("\nAre you sure you want to delete training images (Y/n): ")
        if((check == "n") or (check == "N")):
            return
        elif((check == "Y")):
            break
    
    dir = os.path.dirname("training_data/")
    os.system("rm -rf ./training_data/*")
    print("Files successfully cleared")
