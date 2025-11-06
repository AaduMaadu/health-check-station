import time
import os
import collectFaces
import cleanupTests

def showMenuOptions():
    print("\nSelect a process below:")
    print("1:  Collect training faces")
    print("2:  Train Model")
    print("3:  Classify live")
    print("q or x or 0: Exit")

def runMenu():
    flagExit = False
    while(not flagExit):
        showMenuOptions()
        prompt = input("\nEnter menu selection: ")
        print("")
        if(prompt == "1"):
            print("option 1")
            time.sleep(0.5)
            collectFaces.collectFaces()
        elif(prompt == "2"):
            print("option 2")
            time.sleep(0.2)
            collectFaces.trainModel()
            time.sleep(0.5)
        elif(prompt == "3"):
            print("option 3")
            time.sleep(0.5)
            collectFaces.classify(False)
        elif(prompt == "4"):
            print("option 4")
            time.sleep(0.5)
            cleanupTests.clearData()
        elif((prompt == "q") or (prompt == "x") or (prompt == "0")):
            flagExit = True
        else:
            print("Invalid input...try again...")
        if(not flagExit):
            key = input("\nPress enter to continue...")
            os.system('clear -x')
        

if __name__ == "__main__":
    #entry point
    runMenu()
    print("Program ended")
