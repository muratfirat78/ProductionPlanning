from datetime import timedelta,date
import random
import pandas as pd
import math
from stochastic import *




class Layout(object):
    def __init__(self,usecasename):
        self.Locations = []

    def getLocations(self):
        return self.Locations
        
    def getDistance(self,fromloc,toloc):
        return 1


class Location():
    def __init__(self,locname,locid):
        self.name = locname
        self.resources = []
        self.id = locid

        
    def getResources(self):
        return self.resources
    def getName(self):
        return self.name
    def getID(self):
        return self.id
        

class SimEvent(object):
    def __init__(self,sim,myname,mytype,restype,equiptype,preemptable):
        self.Name = myname
        self.type = mytype
        self.ResourceType = restype # to help assigning 
        self.EquipmentType = equiptype # to help selecting        
        self.precendenceDict = dict() #key: successor event name, val: properties directly transformed to successor event
        self.decisionsDict = dict() #key: progress case name, val: list of decision names
        self.successorDict = dict() #key: successor, val: preceence type, e.g. "Finish to Start" or "Simultaneous Start" or "Simultaneous Finish" 
        self.predecessorDict = dict() #key: predecessor, val: preceence type, e.g. "Finish to Start" or "Simultaneous Start" or "Simultaneous Finish"   
        self.preemptable = preemptable
        self.Simulator = sim
        self.generationPlace = None

        
    def setGenerationPlace(self,plc):
        self.generationPlace = plc
        return 

    def getGenerationPlace(self):
        return self.generationPlace 
        
    def getSimulator(self):
        return self.Simulator

    def getType(self):
        return self.type # this can be "transport", "loading","unloading","process","logistical"

    def isPreemptable(self):
        return self.preemptable  

    def getDecisionsDict(self):
        return self.decisionsDict

    def getPrecendenceDict(self):
        return self.precendenceDict

    def getSuccessorDict(self):
        return self.successorDict

    def getPredecessorDict(self):
        return self.predecessorDict
        
    def getName(self):
        return self.Name

    def getResourceType(self):
        return self.ResourceType
   
    def getEquipmentType(self):
        return self.EquipmentType

############################################################################################################################
class ExecEvent(object):
    def __init__(self,fromloc,toloc,eventype):
        self.EventType = eventype    
        self.ID = eventype.getSimulator().getEventNo()   
        self.FromLocation = fromloc  
        self.ToLocation = toloc  
        self.ProcessTime = None
        self.StartTime = None  
        self.CompletionTime = None
        self.active = False    
        self.Operation = None
        self.Resource = None 
        self.Equipment = None
        self.Processor = None
        self.Items = []
        self.Batch = None
        self.ReservedItems = []
        self.successor = None
        self.predecessor = None
        self.ProgressList = [] #[(resource,(start,end))]
        self.status = "Pending"
        self.Place = None
        self.simcompletionpredecessor = None
        self.simcompletionsuccessor = None
        self.simstartsuccessor = None
        self.simstartpredecessor = None
        self.finishtostartsuccessor = None
        self.finishtostarpredecessor = None
        
        
        self.decisionwaitingtime = 0
        

        self.startdelay = 0
        self.logisticalevents = []
        '''
        if "Create" in self.getEventType().getDecisionsDict():
            for decision_type in self.getEventType().getDecisionsDict()["Create"]:
                algname = eventype.getSimulator().getController().getWorkManager().getAlgorithmSetting()[self.getName()][decision_type]
                algfunction = eventype.getSimulator().getController().getWorkManager().getProductionAlgManager().getDecisionAlgorithms()[decision_type][algname]
                alg_return = algfunction(event)
                if alg_return!= None:
                    if decision_type == 'Select Destination': 
                        self.ToLocation = alg_return.getInputBuffer()
                        
                   
       '''     

       #            Event  -   From       -     To           Equip       Resource    location     Processor    
       #(OprMove)-> TL       OutputBuffer    Trailer        Trailer     Operator     From-loc                    
       #            TT       OutputBuffer   InputBuffer     Trailer     Operator     Equipment                   
       #            TU       Trailer       InputBuffer      Trailer      Operator     To-loc                 

    
       # (OprMove)-> MS       --------        -------        Machine     Operator    Equip-loc    Integer       
       # (OprMove)-> ML       InputBuffer     Machine        Machine     Operator    Equip-loc    Integer     	
       #             MPROC      ------         -------       Machine     Machine     Equip-loc    Integer       
       # (OprMove)-> MU        Machine      OutputBuffer     Machine     Operator    Equip-loc    Integer   

    def setOperation(self,myopr):
        self.Operation = myopr

    def getOperation(self):
        return self.Operation

    def setProcessor(self,pro):
        self.Processor = pro
        return
    def getProcessor(self):
        return self.Processor
    def setFinishToStartSuccessor(self,succ):
        self.finishtostartsuccessor = succ
        return
    def getFinishToStartSuccessor(self):
        return self.finishtostartsuccessor 

    def setFinishToStartPredecessor(self,succ):
        self.finishtostarpredecessor = succ
        return
    def getFinishToStartPredecessor(self):
        return self.finishtostarpredecessor 

    def getDecisionWaitingTime(self):
        return self.decisionwaitingtime

    def increaseDecisionWaitingTime(self):
        self.decisionwaitingtime+=1+60*int(self.getType() in ["Processing","Setup"] or self.getName() == "Machine Loading" )
        return

    def setSimCompletionSuccessor(self,succssr):
        self.simcompletionsuccessor = succssr
        return

    def getSimCompletionSuccessor(self):
        return self.simcompletionsuccessor


        

    def setSimStartSuccessor(self,succssr):
        self.simstartsuccessor = succssr
        return

    def getSimStartSuccessor(self):
        return self.simstartsuccessor


    def setSimStartPredecessor(self,pred):
        self.simstartpredecessor = pred
        
        return

    def getSimStartPredecessor(self):
        return self.simstartpredecessor

        
       

    def getReservedItems(self):
        return self.ReservedItems

    def checkAllAssigned(self,case):

        if case in self.getEventType().getDecisionsDict():
            for decision_type in self.getEventType().getDecisionsDict()[case]:
                if decision_type == "Assign Processor": 
                    if self.getProcessor() == None:
                        return False
                if decision_type == "Assign Equipment":
                    if self.getEquipment() == None:
                        return False
                if decision_type == "Assign Resource":
                    if self.getResource() == None:
                        return False
                if decision_type == 'Select Destination':
                    if self.getToLocation() == None: 
                        return False

        return True

    def getLocation(self):

        if self.getType() == "Loading":
            return self.getFromLocation().getLocation()
        if self.getType() == "Unloading":
            return self.getToLocation().getLocation()
        if self.getType() == "Transport":
            return self.getEquipment()
        if self.getType() in ["Processing","Setup"]: 
            return self.getEquipment().getLocation()     
        if self.getType() == "Logistical":
            return self.getToLocation()
            
        
        return self.getFromLocation().getLocation()

    def setSimCompletionPredecessor(self,pr):
        self.simcompletionpredecessor = pr
        return

    def getSimCompletionPredecessor(self):
        return self.simcompletionpredecessor 
        

    def setPlace(self,pl):
        self.Place = pl
        return
    def getPlace(self):
        return self.Place
        
    def getStatus(self):
        return self.status




    ######################################################################################
    def sampleProcessTime(self,workmgr):

        #workmgr.getSimulator().saveLog("REPORT: sample process time. "+str(self.getName())+", fl?: "+str(self.getFromLocation() == None)+", tl?: "+str(self.getToLocation()== None))

        
        if self.getName() == "Machine Setup":
            self.ProcessTime = self.getEquipment().getSetupTime()
        if self.getName() == "Machine Loading":  
            self.ProcessTime = max(1,int(0.5*self.getEquipment().getOperatingEffort()*self.getItems()[0].getActiveOperation().getRandVar().sampleValue()))
            
        if self.getName() == "Machine Unloading":
            processing_event = self.getFinishToStartPredecessor()
            loading_event = processing_event.getFinishToStartPredecessor()   
            self.ProcessTime = loading_event.getProcessTime()
           
        if self.getName() == "Machine Processing":   
            loading_event = self.getFinishToStartPredecessor()  
            self.ProcessTime = max(1,self.getItems()[0].getActiveOperation().getRandVar().sampleValue()-2*loading_event.getProcessTime())

        if self.getName() in ["Trailer Loading","Trailer Unloading"]:
            self.ProcessTime = 1

        
        if self.getName() == "Trailer Transport" or self.getName() == "Operator Move" or self.getName() == "Bring Equipment":
            #workmgr.getSimulator().saveLog("REPORT: sample process time. "+str(self.getName())+", fl: "+str(self.getFromLocation().getName())+", tl: "+str(self.getToLocation().getName()))
            self.ProcessTime = workmgr.getLayout().getDistance(self.getFromLocation(),self.getToLocation())

        if self.ProcessTime == None:
            workmgr.getSimulator().saveLog("REPORT: NONE sample process time. "+str(self.getName()))

        else:
            self.ProcessTime = math.ceil(self.ProcessTime)
        

        return
    #######################################################################################
   
        
    def setStatus(self,st):
        self.status = st

    def getLogisticalEvents(self):
        return self.logisticalevents
    def getStartDelay(self):
        return self.startdelay

    def increaseStartDelay(self):
        self.startdelay+=1
        return 
        
    def getProgressList(self):
        return self.ProgressList
        
    def setProcessTime(self,mytime):
        self.ProcessTime = mytime
        return

    def setCompletionTime(self,mytime):
        self.CompletionTime = mytime
        return

    def getCompletionTime(self):
        return self.CompletionTime    
   
   

    def getTotalProgress(self):
        return sum([(x[1][1] - x[1][0]) for x in self.getProgressList()])
 
    def setPredecessor(self,myev):
        self.predecessor = myev
        return
        
    def getPredecessor(self):
        return self.predecessor
        
    def setSuccessor(self,mysucc):
        self.successor = mysucc
        if mysucc.getPredecessor() == None:
            mysucc.setPredecessor(self)
        return
    def getSuccessor(self):
        return self.successor
    
    def getEventType(self):
        return self.EventType

    def getName(self):
        return self.EventType.getName()

    def setItemSource(self,myres):
        self.ItemSource = myres
        return 
        
    def getItemSource(self):
        return self.ItemSource

    def getItems(self):
        return self.Items

    def setBatch(self,bt):
        self.Batch = bt
        return 

    def getBatch(self):
        return self.Batch

    def getResource(self):
        return self.Resource
        
    def setResource(self,myres):
        self.Resource = myres
        return 
        F
    def getEquipment(self):
        return self.Equipment
        
    def setEquipment(self,myequip):
        self.Equipment = myequip
        return

    def print(self):
        return
        
    def getProcessTime(self):
        return self.ProcessTime 

    def getFromLocation(self):
        return self.FromLocation
    
    def setFromLocation(self,myloc):
        self.FromLocation = myloc
        return 

    
    def getToLocation(self):
        return self.ToLocation
    
    def setToLocation(self,myloc):
        self.ToLocation = myloc
        return 
   
    def getID(self):
        return self.ID
 
    def setActive(self):
        self.active = True
        return 
    def setInActive(self):
        self.active = False
        return 
        
    def IsActive(self):
        return self.active
         
    def setStartTime(self,mystrt):
        self.StartTime = mystrt
    def getStartTime(self):
        return self.StartTime 

    def setCompletionTime(self,mystrt):
        self.CompletionTime = mystrt
    def getCompletionTime(self):
        return self.CompletionTime 

    def getName(self):
        return self.getEventType().getName()

    def getType(self):
        return self.getEventType().getType()
        
        
##################################################################################################################################      



##################################################################################################################################    
class Resource(object):
    def __init__(self,myname,myid,mytype,mycap,sim,workmgr,avshifts):
        self.Simulator = sim
        self.WorkMgr = workmgr
        self.Type = mytype
        self.capacity = mycap
        self.Items = [] 
        self.LocationData= [] # [{"Entity": Name, "EntityID":...,"EventName":...,"EventID":...,"LocationID"",...,"LocationName":...,,"ArrivalTime":...,"}]
        self.location = None
        self.Available = False # changes with shift availability
        self.Idle = False # changes with event executions
        self.MyEvents = []
        self.AssignedEvents = []
        self.ID = myid
        if myname == None: 
            self.Name = mytype+"_"+str(self.ID)
        else:
            self.Name = myname
        self.Itemcriteria = dict()
        self.processtype = None
        self.AvailableShifts = avshifts
        self.Batches = []

    def getProcessType(self):
        return self.processtype
    def setProcessType(self,mypr):
        self.processtype = mypr
        return

    def getBatches(self):
        return self.Batches

    def getAvailableShifts(self):
        return self.AvailableShifts

    def getLocationData(self):
        return self.LocationData
        
    def getItemCriteria(self):
        return self.Itemcriteria


    def getCapacity(self):
        return self.capacity

    def setItemCriteria(self,resource):
        return 

    def setID(self,myid):
        self.ID = myid
        return

    def setLocation(self,myloc):
        self.location = myloc
        return
    def getLocation(self):
        return self.location

    
    def setAvailable(self,status):
        self.Available = status
        return
    def isAvailable(self):
        return self.Available

    def setIdle(self,status):
        self.Idle = status
        return
    def isIdle(self):
        return self.Idle 
   
    def getWorkMgr(self):
        return self.WorkMgr

        
    def getID(self):
        return self.ID
       
    def getName(self):
        return self.Name  

    def setName(self,nm):
        self.Name = nm
        return 
        
    def getType(self):
        return self.Type
    def print(self):
        print("Res: ",self.Type,", cap: ",self.capacity)
    def getItems(self):
        return self.Items
        
    def getSimulator(self):
        return self.Simulator

    def getMyEvents(self):
        return self.MyEvents

    def getAssignedEvents(self):
        return self.AssignedEvents

    def getNextAvailableTime(self):
        return self.getSimulator().getTime()

    
#_______________________________________________________________________       
class Process(object):
    def __init__(self,demand,name,myid,dist):

        self.MyRandVar = RandomVar()
            
        if dist == 'LogNormal':
            self.MyRandVar = LogNormalVar()
        if dist == 'Normal':
            self.MyRandVar = NormalVar()
       

        self.ExecutionData= [] # {"OperationName","ProcessID","ResourceID","Resource","Start","Completion","DemandID","Product","NrItems"}      
        self.Name = name
        self.ID = myid
        self.AlternativeResources = []
        self.Cancelled = False
        self.Finished = False  # when read from input file.
        self.SimFinished = False
        self.start = None  # from input file
        self.completion = None
        self.Demand = demand
        self.simplanned = False
        self.status = None
        self.ProcessMachine = None
        self.orgStart = None 
        self.orgCompletion = None
        self.orgMachine = None
        self.orgStatus = None
        self.ReferenceName = None

    def setSimFinished(self):
        self.SimFinished = True
        return

    def resetSimFinished(self):
        self.SimFinished = False
        return

    def isSimFinished(self):
        return self.SimFinished
        

    def setReferenceName(self,nm):
        self.ReferenceName = nm
        return 
    def getReferenceName(self):
        return self.ReferenceName
        
        
    def setOriginalStart(self,myst):
        self.orgStart = myst
        return
    def getOriginalStart(self):
        return self.orgStart 

    def setOriginalCompletion(self,myst):
        self.orgCompletion = myst
        return
    def getOriginalCompletion(self):
        return self.orgCompletion

    def setOriginalMachine(self,myst):
        self.orgMachine = myst
        return
    def getOriginalMachine(self):
        return self.orgMachine 


    



    def setStatus(self,myst):
        self.status = myst
        return

    def setProcessMachine(self,mymach):
        self.ProcessMachine = mymach
        return 

    def getProcessMachine(self):
        return self.ProcessMachine 
         

    def getStatus(self):
        return self.status
    


    def setSimPlanned(self):
        self.simplanned = True
        return
    def isSimPlanned(self):
        return self.simplanned
          
    
    def getDemand(self):
        return self.Demand
    def getExecutionData(self):
        return self.ExecutionData

    def setStart(self,mystrt,sim):
        self.start = sim.getRealTime()
        return
        
     
    def setStart(self,mytime):
        self.start = mytime
        return
    def getStart(self):
        return self.start

    def setFinished(self):
        self.Finished = True
        return

    def isFinished(self):
        return self.Finished 

    def setName(self,nm):
        self.Name = nm
        return
        
    def getStart(self):
        return self.start
    
    def setCompletion(self,mytime):
        self.completion = mytime
        return
    def getCompletion(self):
        return self.completion

        

    def setCancelled(self):
        self.Cancelled = True
        return

    def isCancelled(self):
        return self.Cancelled 
        

    def getRandVar(self):
        return self.MyRandVar
    
    def getProcessTime(self): 
        return self.getRandVar().sampleValue()

    def getAlternativeResources(self):
        return self.AlternativeResources 
        
    def getName(self):
        return self.Name
    def getID(self):
        return self.ID
 
        
#------------------------------------------------------------------------------------------------------
class DemandType(object):
    def __init__(self,myno,myid,name):
        
        self.PN = myno
        self.ID = myid
        self.Processes = [] # assumed sequential processes..
        self.Predecessors =  dict() # key: pred, val: multiplier
        self.Successors =  dict() # key: successor, val: multiplier
        self.Name = name

    def getID(self):
        return self.ID

    def getProcesses(self):
        return self.Processes

    def getName(self):
        return self.Name
        

    def getPredecessors(self):
        return self.Predecessors
        
 
    def getSuccessors(self):
        return self.Successors

    def getPN(self):
        return self.PN

    
#-------------------------------------------------------------------------------------------------------------------------     
class Demand(object):
    def __init__(self,ddline,myid,demtype,quantity):
        self.deadline = ddline
        self.Items = [] 
        self.InfoDictionary = dict()
        self.DemandType = demtype
        self.Quantity = quantity
        self.MyID = myid
        self.MILPCompletion = None
        self.reference = None
        self.releaseDate = None
        self.myBatches = dict() # key: batchid, val: batch obj

    def getBatches(self): # initailly all items
        return self.myBatches

    def createBatch(self):
        mybatch = Batch(len(self.getBatches()),self)
        self.getBatches()[mybatch.getID()] = mybatch
        mybatch.setOperations()
        return mybatch

    def setReleaseDate(self,dt):
        self.releaseDate = dt
        return

    def getReleaseDate(self):
        return self.releaseDate 
      
        

    def setReference(self,rf):
        self.reference = rf
        return

    def getReference(self):
        return self.reference

    def setMILPCompletion(self,dt):
        self.MILPCompletion = dt
        return

    def getMILPCompletion(self):
        return self.MILPCompletion
    
        
    def getID(self):
        return self.MyID

    def getDemandType(self):
        return self.DemandType
 
    def getInfoDictionary(self):
        return self.InfoDictionary

   
    def getQuantity(self):
        return self.Quantity
        

    def getMyType(self):
        return self.ItemType 
        
    def getItems(self):
        return self.Items
        
    def print(self):     
        return

    def getDeadline(self):
        return self.deadline

   
#_______________________________________________________________________        
class Item(object):
    def __init__(self,demand,myid):
       
      
        self.location = None
        self.ID = myid
        self.Demand = demand
        self.Reserved = False  # True means a request exists, not that an event owns this item.
        self.reservedEvent = None
        self.myBatch = None
       

    def setReserved(self, reserved):
        self.Reserved = reserved

    def isReserved(self):
        return self.Reserved

    def setReservedEvent(self,ev):
        self.reservedEvent = ev
        return 



    def getReservedEvent(self):
        return self.reservedEvent
 
    def getActiveOperation(self):

        oprseq = self.getDemand().getFinalProduct().getOperationSequences()[self.getDemand().getID()]

        for opr in oprseq:
            if opr.isCancelled() or opr.isFinished() or opr.getName() == "Unknown":
                continue
            if opr.isSimFinished():
                continue
            return opr
                
        return None

   

    def setLocation(self,myloc):
        self.location = myloc
        return
    def getDemand(self):
        return self.Demand

    def getLocation(self):
        return self.location
    def getID(self):
        return self.ID

               
       


    def setBatch(self,bt):
        self.myBatch = bt
        return 
        
    def getBatch(self):
        return self.myBatch


    
############################################################################################################     
class Batch(object):
    def __init__(self,myid,dem):
        self.items = []
        self.id = myid
        self.OperationProgress = []  # key: operation, val: status (True/False): True: Not to do | False: To do
        self.reservedEvent = None
        self.MyDemand = dem

    def getDemand(self):
        return self.MyDemand

    def setOperations(self):
    
        if len(self.getOperationProgress()) == 0:
            oprseq = self.getDemand().getFinalProduct().getOperationSequences()[self.getDemand().getID()]
            for opr in oprseq:
                if opr.isCancelled() or opr.isFinished() or opr.getName() == "Unknown":
                    self.getOperationProgress().append((opr,True))
                else:
                    self.getOperationProgress().append((opr,False))
        else: 
            pass # when this batch is created from a previous batch, then here will be active.

        return


    def addItem(self,item):
        self.getItems().append(item)
        item.setBatch(self)
        return

    def setReservedEvent(self,ev):
        self.reservedEvent = ev
        for item in self.getItems():
            item.setReservedEvent(ev) 
        return

    def getReservedEvent(self):
        return self.reservedEvent

    def getID(self):
        return self.id

    def getItems(self):
        return self.items


    def setItems(self,itlst):
        self.items = itlst
        return 

    def getOperationProgress(self):
        return self.OperationProgress

    def getActiveOperation(self):
        
        for oprtuple in self.getOperationProgress():
            if not oprtuple[1]:
                return oprtuple[0]

        return None

    def toString(self):
        return "Batch demand "+str(self.getDemand().getFinalProduct().getPN())+":"+str(self.getID())+"("+str(len(self.getItems()))+")"
        
        


