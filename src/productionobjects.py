from simulator import *
from datetime import timedelta,date
from productionalgs import *



class Inventory(Resource):
    
    def __init__(self,mycap,myloc,sim,workmngr):
        super().__init__("Central_Inventory",workmngr.giveResouceID(),"Inventory",mycap,sim,workmngr,None)
        self.InputBuffer = Buffer("Input",None,1000000,sim,workmngr)
        self.OutputBuffer = Buffer("Output",None,1000000,sim,workmngr)
        self.setLocation(myloc)
        self.InputBuffer.setLocation(myloc)
        self.OutputBuffer.setLocation(myloc)


    def getInputBuffer(self):
        return self.InputBuffer 
    def getOutputBuffer(self):
        return self.OutputBuffer 
       
#_________________________________________________________________________
class Buffer(Resource):
    def __init__(self,buftype,mach,mycap,sim,workmngr):
       
        super().__init__((mach.getName() if mach != None else "Central")+"_"+buftype,workmngr.giveResouceID(),str(buftype)+"Buffer",mycap,sim,workmngr,None)
        self.BufferType = buftype
        self.machine = mach


    def getMachine(self):
        return self.machine
        
    def isInputType(self):   
        if self.BufferType == "Input":
            return True
        return False

 
    def addItem(self,myitem):     
        #print(" > "+str(self.getSimulator().getTime())+": adding item to "+self.getName())
        self.getItems().append(myitem)
        
        myitem.setLocation(self.getLocation())
        
        return
        
    def removeItem(self,myit):  
        self.getItems().remove(myit)  
        return

    def getUnreservedItems(self):
        return [item for item in self.getItems() if not item.isReserved()]
##########################################################################################################  
    def generateEvent(self,display):


        if not self in self.getWorkMgr().getEventGenerationDict():
            return

        eventtype = self.getWorkMgr().getEventGenerationDict()[self]

            
        unreserved_items = self.getUnreservedItems()
        
        if display: 
            self.getSimulator().saveLog("REPORT: event generation at "+self.getName()+", items: "+(("["+str(self.getItems()[0].getID()) if len(self.getItems()) >0 else '')+"-"+(str(self.getItems()[-1].getID())+"]" if len(self.getItems())>0 else ''))+", unreserved items: "+(("["+str(self.getUnreservedItems()[0].getID()) if len(self.getUnreservedItems()) >0 else '')+"-"+(str(self.getUnreservedItems()[-1].getID())+"]" if len(self.getUnreservedItems())>0 else 'No unreserved items!')))
        
        if len(unreserved_items) == 0:
            if display: 
                self.getSimulator().saveLog("REPORT: Returning event generation at "+self.getName()+", items: "+str(len(self.getItems())))
                self.getSimulator().saveLog("REPORT: Returning event generation at "+self.getName()+", items: "+("["+str(self.getItems()[0].getID())+"-"+str(self.getItems()[-1].getID())+"]" if len(self.getItems())>0 else ''))
                self.getSimulator().saveLog("REPORT: Returning event generation at "+self.getName()+", items: "+(("["+str(self.getItems()[0].getID()) if len(self.getItems()) >0 else '')+"-"+(str(self.getItems()[-1].getID())+"]" if len(self.getItems())>0 else ''))+", unreserved items: "+(("["+str(self.getUnreservedItems()[0].getID()) if len(self.getUnreservedItems()) >0 else '')+"-"+(str(self.getUnreservedItems()[-1].getID())+"]" if len(self.getUnreservedItems())>0 else 'No unreserved items!')))
                                            
            return
        if (self.isInputType() and self.getMachine() == None):
            return

        # Selection handles one order at a time, so each arriving order needs a request.
        # Requests share the open items: they do not own the order that created them.
        items_by_order = {}
        for item in unreserved_items:
            items_by_order.setdefault(item.getDemand(), []).append(item)

        for order_items in items_by_order.values():
            generated_event = ExecEvent((None if self.isInputType() else self),None,eventtype)
            generated_event.setEquipment(self.getMachine() if eventtype.getName() == "Machine Setup" else None)
            self.getSimulator().getEventQueue()["Pending"].append(generated_event)
            for item in order_items:
                item.setReserved(True)

            if display:
                self.getSimulator().saveLog("REPORT: Generated "+generated_event.getName()+"("+str(generated_event.getID())+") at "+self.getName()+", openly reserved items: "+str(len(order_items)))
              
        return
############################################################################################################      
class Instance(object):
    def __init__(self,usecasename):

        self.inputdate = None
        self.NoOrders = 5
        self.SelectDestinationAlg = ""
        self.SelectItemsTL = ""
        self.SelectItemsMS = ""
       
    
        self.SchedulingHorizon = 10  # no.weeks
        self.Orders = dict()
        self.StartDate = None
        self.RandomSeed = None
       
        self.SelectedOrders = []
        self.itemid = 0
        self.resourceid = 0   
        self.demandid = 0
        self.CentralInventory = None
        self.Schedules = []

    def getDescriptionDict(self):
        mydict = {}

        mydict["NoOrders"] = [self.getNoOrders()]
        mydict["SelectDestinationAlg"] = [self.getSelectDestinationAlg()]
        mydict["SchedulingHorizon"] = [self.getSchedulingHorizon()]
        mydict["SelectItemsTL"] = [self.getSelectItemsTL()]

        return 

    def getSelectDestinationAlg(self):
        return self.SelectDestinationAlg

    def setSelectDestinationAlg(self,alg):
        self.SelectDestinationAlg = alg
        return 

    def getSelectItemsTL(self):
        return self.SelectItemsTL

    def setSelectItemsTL(self,alg):
        self.SelectItemsTL = alg
        return

    def getSelectItemsMS(self):
        return self.SelectItemsMS

    def setSelectItemsMS(self,alg):
        self.SelectItemsMS = alg
        return

    def getSchedules(self):
        return self.Schedules


    def printInstance(self):
        return "Instance_Orders "+str(len(self.getSelectedOrders()))+"_Start Date "+str(self.getStartDate().date())+"_Sch.Horizon "+str(self.getSchedulingHorizon())+" weeks "

    def setCentralInventory(self,cinv):
        self.CentralInventory = cinv
        return 



    
    def getCentralInventory(self):
        return self.CentralInventory

    def getResources(self):
        return self.Resources
        

    def setInputDate(self,dt):
        self.inputdate = dt 
        return

    def getInputDate(self):
        return self.inputdate

    def getUsecasename(self):
        return self.Usecasename


    def getNoOrders(self):
        return self.NoOrders

    def setNoOrders(self,noord):
        self.NoOrders = noord

    def getSchedulingHorizon(self):
        return self.SchedulingHorizon

    def setSchedulingHorizon(self,sch_h):
        self.SchedulingHorizon = sch_h
        return

    def setStartDate(self,sdt):
        self.StartDate = sdt
        return

    def getStartDate(self):
        return self.StartDate


    def getRandomSeed(self):
        return self.RandomSeed

    def getProducts(self):
        return self.Products


    def getProductionOrders(self):
        return self.ProductionOrders

    def getSelectedOrders(self):
        return self.SelectedOrders

        
    #def get(self):
     #return self.


    def giveItemID(self):
        self.itemid+=1
        return self.itemid


    def giveResouceID(self):
        self.resourceid+=1
        return self.resourceid

    def giveDemandID(self):
        self.demandid+=1
        return self.demandid
    


###########################################################################################################
class Schedule(object):
    def __init__(self,datadate,constructiondate,algname,data_df,workmgr):

        

        self.MyInstance = None
        self.DataExportDate = datadate
        self.ConstuctionDate = constructiondate
        self.AlgorithmName = algname
        self.DataFrame = data_df
        self.Parameters = dict() # key: param name, val: param value

        workmgr.getSimulator().saveLog("REPORT: Constructing schedule: "+str(algname)+", cons date"+str(constructiondate))
       
        if "Work Orders/Start" in self.DataFrame.columns: 
            workmgr.getSimulator().saveLog("REPORT: Work Orders/Start column made datetime ")
            self.DataFrame["Work Orders/Start"] = pd.to_datetime(self.DataFrame["Work Orders/Start"], format="%Y-%m-%d %H:%M:%S")
        if "Work Orders/End" in self.DataFrame.columns:        
            workmgr.getSimulator().saveLog("REPORT: Work Orders/End column made datetime ")
            self.DataFrame["Work Orders/End"] = pd.to_datetime(self.DataFrame["Work Orders/End"], format="%Y-%m-%d %H:%M:%S")
        if "Deadline" in self.DataFrame.columns:     
            workmgr.getSimulator().saveLog("REPORT: Deadline column made datetime ")
            self.DataFrame["Deadline"] = pd.to_datetime(self.DataFrame["Deadline"], format="%Y-%m-%d %H:%M:%S")

        
        self.KPIDict = dict()
        self.Demands = dict() # demandid, demand obj
        self.DemandOperations = dict() #demandid, (operation,(res,(start,end))))
        self.ShiftSchedules = dict() #key: day, val: dict: key: shiftno, val: dict: key: machine, val: dataframe

        self.shiftsinfo = {3: [x for x in range(8)],1:[x for x in range(8,17)],2:[x for x in range(18,24)]}

        self.KPIDict["Tardiness"] = dict()  # key: demandid, val: TRUE/FALSE
        self.KPIDict["Completion"] = dict()  # key: demandid, val: TRUE/FALSE
        self.KPIDict["Lateness"] = dict()  # key: demandid, val: full days overdue
        self.MinDate = None
        self.MaxDate = None
        self.MyWeeks = []
        self.MyDays = []

        machines_df = self.DataFrame[(self.DataFrame["Processing Machine"] != "-") & (self.DataFrame["Processing Machine"] != "OUT - Outsourced activity_(OUT - Outsourced)")]

        self.MaxDate =machines_df["Work Orders/End"].max()
        self.MinDate =machines_df["Work Orders/Start"].min()

        self.MinDate = self.MinDate.replace(hour=0, minute=0, second=0, microsecond=0)

        try:
            currentday = self.MinDate
            while currentday <= self.MaxDate:
                if currentday.weekday() < 5:
                    self.MyDays.append(currentday)
                if currentday.weekday() == 0:
                    self.MyWeeks.append(currentday)
                currentday = currentday+timedelta(minutes = 24*60)
        except Exception as e:
            workmgr.getSimulator().saveLog("ERROR: In finding weeks "+str(e))

            

        try:
            demands_df = self.DataFrame.groupby(["ID","Product","Product/ID","Quantity To Produce","Deadline","Reference"])[['Work Orders/Work Center','Work Orders/Work Center/ID','Processing Machine','Work Orders/Operation','Operation Order','Work Orders/Expected Duration','Work Orders/Start','Work Orders/End','Work Orders/Status']].agg(lambda x:list(x)).reset_index()
    

            workmgr.getSimulator().saveLog("REPORT:  main df size: "+str(len(self.DataFrame)))

            workmgr.getSimulator().saveLog("REPORT:  demands df size: "+str(len(demands_df)))

            
            for i,r in demands_df.iterrows():
            
                if r['ID'] in workmgr.getDemands(): 
                    self.Demands[r['ID']] = workmgr.getDemands()[r['ID']]
                    
                    opr_seq = self.Demands[r['ID']].getFinalProduct().getOperationSequences()[self.Demands[r['ID']].getID()]
                    self.DemandOperations[r['ID']] = dict()
                    curr_scheduled = False; order_comp = None
                   
                    for oprind in range(len(opr_seq)):
                        
                        if r['Work Orders/Status'][oprind] == "Scheduled":
                            
                            myopr = opr_seq[oprind]
                            curr_scheduled = True 
                            oprname = r['Work Orders/Operation'][oprind]
                            opr_start = r['Work Orders/Start'][oprind]
                            opr_completion = str(r['Work Orders/End'][oprind])
                            opr_machine =  r['Processing Machine'][oprind]
                            self.DemandOperations[r['ID']][myopr] = (opr_machine,(opr_start,opr_completion))
                            order_comp = r['Work Orders/End'][oprind]
                            
                        else:
                            order_comp = None; curr_scheduled = False

                    if curr_scheduled:
                        deadline = self.Demands[r['ID']].getDeadline()
                        self.KPIDict["Tardiness"][r['ID']] = deadline < order_comp
                        self.KPIDict["Lateness"][r['ID']] = max(0, (order_comp - deadline).days)
                        self.KPIDict["Completion"][r['ID']] =  True
                    else:
                        self.KPIDict["Lateness"][r['ID']] = 0
                        self.KPIDict["Completion"][r['ID']] =  False
 
                else:
                    workmgr.getSimulator().saveLog("ERROR: demand not found for ID "+str(r['ID'])+", in main dF?: "+str(r['ID'] in self.DataFrame["ID"])+", in orginial? "+str(r['ID'] in demands_df["ID"]))


         
        except Exception as e:
            workmgr.getSimulator().saveLog("ERROR: In schedule reading.... "+str(e))

###############################################################################################################
    def getMyWeeks(self):
        return self.MyWeeks
    def getMyDays(self):
        return self.MyDays

    def getInstance(self):
        return self.MyInstance 
        
    def findMachineShift(self,day,workmgr):

        try: 
            machines_df = self.DataFrame[(self.DataFrame["Processing Machine"] != "-") & (self.DataFrame["Processing Machine"] != "OUT - Outsourced activity_(OUT - Outsourced)")]
    
            currentday = day.replace(hour=0, minute=0, second=0, microsecond=0)

            if currentday < self.getMinDate() or currentday > self.getMaxDate():
                workmgr.getSimulator().saveLog("REPORT: schedule requested day "+str(currentday)+" not in schedule, min date: "+str(self.MinDate)+", max date: "+str(self.MaxDate)) 
                return None

            workmgr.getSimulator().saveLog("REPORT: schedule requested day "+str(currentday)+" in schedule? "+str(currentday in self.getShiftSchedules())) 
            if not currentday in self.getShiftSchedules():
    
                self.getShiftSchedules()[currentday] = dict()
    
                machines = dict()  # name, obj
                
                for res in workmgr.getResources():
                    if res.getType() == "Machine" and res.getProcessType() == "Metal forming":
                        machines[res.getName()] = res
    
                for shftno,shfthours in self.getShiftsInfo().items():
                    shiftstart = currentday+timedelta(minutes = shfthours[0]*60);
                    shiftend = currentday+timedelta(minutes = shfthours[-1]*60+59)

                    
                    self.getShiftSchedules()[currentday][shftno] = dict()
                    for machname,mach in machines.items():
                        if shftno == 3:
                            if not mach.IsAutomated():
                                continue
                        machine_df = machines_df[machines_df["Processing Machine"] == machname]
                        mach_shift_df = machine_df[(machine_df["Work Orders/End"] >=  pd.Timestamp(shiftstart)) & (machine_df["Work Orders/Start"] <= pd.Timestamp(shiftend))]
                        
                        self.getShiftSchedules()[currentday][shftno][mach] = mach_shift_df

            return self.getShiftSchedules()[currentday]
                    
        except Exception as e:
            workmgr.getSimulator().saveLog("ERROR: In finding shift schedules of machines for day "+str(currentday)+" -> "+str(e))
        
       

        return None
################################################################################################################    

##############################################################################################################

    def getShiftsInfo(self):
        return self.shiftsinfo
        
    def getShiftSchedules(self):
        return self.ShiftSchedules

    def getMinDate(self):
        return self.MinDate
       
    def getMaxDate(self):
        return self.MaxDate  
        
    def getTardyDemands(self):

        return sum([int(tardy) for d,tardy in self.KPIDict["Tardiness"].items()])

    def getTotalLatenessDays(self):

        return sum([int(days) for d,days in self.KPIDict["Lateness"].items()])

    def getCompletedDemands(self):

        return sum([int(completed) for d,completed in self.KPIDict["Completion"].items()])
       
        
    def calculateKPIs(self):

        #no tardy orders
        
        


        return 

    def getDemands(self):
        return self.Demands

    def getDemandOperations(self):
        return self.DemandOperations

    def getKPIs(self):
        return self.KPIDict
            

    def getDataExportDate(self):
        return self.DataExportDate 
    def getConstuctionDate(self):
        return self.ConstuctionDate 

    def getAlgorithmName(self):
        return self.AlgorithmName
    def getDataFrame(self):
        return self.DataFrame


        
#_______________________________________________________________________  
class Machine(Resource):
    
    def __init__(self,machcode,myid,nrprocessors,myloc,myname,OprtingShifts,processtype,automated,mycap,Alternatives,Setup,OprtingEffort,sim,workmngr):
        super().__init__(myname,myid,"Machine",mycap,sim,workmngr,OprtingShifts)
        self.InputBuffer = Buffer("Input",self,1000000,sim,workmngr)
        self.OutputBuffer = Buffer("Output",self,1000000,sim,workmngr)
        self.setLocation(myloc)
        if myloc!= None:
            myloc.getResources().append(self)
        self.InputBuffer.setLocation(myloc)
        self.OutputBuffer.setLocation(myloc)
        self.automated = automated
        self.ProcessType = processtype
        self.OperatingEffort = OprtingEffort
        self.Alternatives = Alternatives
        self.MachineCode = machcode
        self.setuptime = Setup
    
        self.ProgressDict = dict() # key: processevent, val: (start,end), all in simtime
        self.ProcessMatch = dict() #key: processorid  val: processevent
        self.NoProcessors = nrprocessors
        self.suspendedEvent = None
        self.ProgressList = [] # [(event,(st,cp))]
        self.suspendedevents = dict() # key: event, val: processor
        

    
    def getSuspendedEvents(self):
        return self.suspendedevents

        
    def getProgressList(self):
        return self.ProgressList
    
    def getSuspendedEvent(self):
        return self.suspendedEvent
    def setSuspendedEvent(self,myev):
        self.suspendedEvent = myev
        return

    def getProcessor(self):

        used_pocessors = [p for p in self.ProcessMatch.values()]

        available_processors = [p for p in range(self.NoProcessors) if not p in used_pocessors]

        if len(available_processors) > 0:
            return available_processors[0]
                
        return None

    def getProcessMatch(self):
        return self.ProcessMatch
            
    def getNoProcessors(self):
        return self.NoProcessors


    def getSetupTime(self):
        return self.setuptime

    def setSetupTime(self,st):
        self.setuptime = st
        return 


    def getOperatingEffort(self):
        return self.OperatingEffort

    def setOperatingEffort(self,opf):
        self.OperatingEffort = opf
        return

    def getMachineCode(self):
        return self.MachineCode
        
    def getInputBuffer(self):
        return self.InputBuffer 
    def getOutputBuffer(self):
        return self.OutputBuffer 
    def IsAutomated(self):
        return self.automated

    def setAutomated(self,at):
        self.automated = at
        return 


    def checkShiftChange(self,shift):
        self.Available = shift in self.getAvailableShifts()
        return

    def getAlternatives(self):
        return self.Alternatives

    def getNextAvailableTime(self):

        if not self.isAvailable(): 
            return None

        sim_time = self.getSimulator().getTime()
        
        if self.getProcessor() != None:
            return sim_time

        # All processors busy: check when the earliest active step finishes
        remaining_times = []
        for event,processor in self.getProcessMatch().items():

            # (mach1,(480,960)),(mach1,(1440,1700)), current time: 1600
            actual_progress = 0 
            for progrtuple in event.getProgressList():
                if progrtuple[1][1] < self.getSimulator().getTime():
                    actual_progress+= progrtuple[1][1]-progrtuple[1][0]
                else:
                    actual_progress+= self.getSimulator().getTime()-progrtuple[1][0]

            if event.getProcessTime() != None: 
                remaining_time = event.getProcessTime() - actual_progress
            else:                
                event.sampleProcessTime(self.getSimulator().getController().getWorkManager())
                remaining_time =event.getProcessTime()
                
            remaining_times.append(remaining_time)

   
        return min(remaining_times)+sim_time
        

    def calculationUtilization(self):

        # machine processing events


        return 
        
#___________________________________________________________________________________________
class Operator(Resource):
    
    def __init__(self,myname,avshifts,mycap,sim,workmngr):
        super().__init__(myname,workmngr.giveResouceID(),"Operator",mycap,sim,workmngr,avshifts)
        
     
    def checkShiftChange(self,shift):
        if not shift in self.getAvailableShifts():
            self.Status = "Unavailable"
        else:
            self.Status = "Idle" # assuming that an operator only works in one shift during the day.
            
        return

#_________________________________________________________________________________________
class Trailer(Resource):
    def __init__(self,mycap,sim,workmngr):
        super().__init__(None,workmngr.giveResouceID(),"Trailer",mycap,sim,workmngr,None)  
        self.location = None
        self.destination = None
    
    
    def setDestination(self,mydest):
        self.destination = mydest
        return
    def getDestination(self):
        return self.destination
 
#_______________________________________________________________________       
class Operation(Process):
    def __init__(self,demand,name,myid,proctime,processtimedist,order):
        super().__init__(demand,name,myid,processtimedist)
        self.SequenceOrder = order
        
        self.getRandVar().getSampling().append(proctime) 


    def getSequenceOrder(self):
        return self.SequenceOrder
#_______________________________________________________________________          
class Product(DemandType):
    def __init__(self,pn,myid,name):
        super().__init__(pn,myid,name)
        self.OperationSequences = dict() #key: Order_ID, val: [Operations]
       

    def getOperationSequences(self):
        return self.OperationSequences
#_______________________________________________________________________  
class ProductionOrder(Demand):
    def __init__(self,ddline,myid,demtype,quantity):
        super().__init__(ddline,myid,demtype,quantity)

        self.SimExecutionData = []
       
     
    def getFinalProduct(self):
        return self.getDemandType() #converting terminology

    
    def resetSimOperations(self):

        oprseq = self.getFinalProduct().getOperationSequences()[self.getID()]

        for opr in oprseq:
            opr.resetSimFinished()
           
        return 

    def getSimExecData(self):
        return self.SimExecutionData

    def printOrder(self):

   
        return "Order "+self.getFinalProduct().getPN()+", Q: "+str(self.getQuantity())+", d: "+str(self.getDeadline())+", oprs: "+str([o.getName()+"("+str(o.getRandVar().sampleValue())+")" for o in self.getFinalProduct().getOperationSequences()[self.getID()]])

   
