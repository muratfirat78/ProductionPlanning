from simulator import *
from datetime import timedelta,date
from productionobjects import *
from productionalgs import *
from productiondata import *
from datetime import timedelta,date,datetime
import numpy as np
import pandas as pd



#################################################################################
class ShopFloorManager(OperationsManager): 
    def __init__(self,sim):
        super().__init__(sim)

       
        self.all_pns = [str(x) for x in range(1000)]
        self.setAlgorithmManager(ProductionAlgManager(sim,self))
        self.setDataManager(ProductionDataManager(sim,self))
      
        ## Basic data for instances
        self.Products = dict() # key: ID, val: object
        self.ProductionOrders = dict() # key: ID, val: object
        self.EDDOrders = []
        self.Resources = []
      
        self.SelectedOrders = []
        self.PerformanceRun = True
        
        self.inputdate = None
        self.AlgorithmSetting = dict() # key: event name, val: (Decision name, Algorithm name)
        self.MySchedules = []
        self.CurrentInstance = None


        self.Layout = Layout('')
        centralloc = Location("CentralBuffer_Location",len(self.Layout.getLocations()))
        self.Layout.getLocations().append(centralloc)
        self.CentralInventory = Inventory(10000,centralloc,sim,self) 
      
       
        # SimEvent: sim,myname,mytype,restype,equiptype,preemptable

        casefromfile = True
  
        self.getDataManager().getObjectFeatures()["ProductionOrder"] = [("FinalProduct","Product")]
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("FinalProductID","Product/ID"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("ID","ID"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("DF_Index","Index"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("Quantity","Quantity To Produce"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("ProductUnit","Unit"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("State","State"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("DeadLine","Deadline"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("RawMaterial","Components/Product"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("RawMaterialID","Components/Product/ID"))
        self.getDataManager().getObjectFeatures()["ProductionOrder"].append(("RawMaterialMultiplier","Components/Quantity To Consume"))



        self.getDataManager().getObjectFeatures()["Product"] = [("ProductName","Product")]
        self.getDataManager().getObjectFeatures()["Product"].append(("ID","Product/ID"))
        
        self.getDataManager().getObjectFeatures()["RawMaterial"] = [("ProductName","Components/Product")]
        self.getDataManager().getObjectFeatures()["RawMaterial"].append(("ID","Components/Product/ID"))

    ###############################################################################


    def setCurrentInstance(self,myins):
        self.CurrentInstance = myins
        return
    
    def getCurrentInstance(self):
        return self.CurrentInstance
        

    def getMySchedules(self):
        return  self.MySchedules

    def setInputDate(self,inpdt):
        self.inputdate = inpdt
        return

    def getInputDate(self):
        return self.inputdate
    def isPerformanceRun(self):
        return self.PerformanceRun


    def getCurrentShiftEnd(self):
        
        curr_shiftstart = (self.getSimulator().getTime()//self.getSimulator().getShiftMinutes())*self.getSimulator().getShiftMinutes()
 
        return curr_shiftstart+self.getSimulator().getShiftMinutes()

    def getEDDOrders(self):
        return self.EDDOrders

        
    def getProducts(self):
        return self.Products
        
    def getOrders(self):
        return self.Orders
        
    def getResources(self):
        return self.Resources 
    

    def getCentralInventory(self):
        return self.CentralInventory
        #################################################################################################################################
    def getProductionAlgManager(self):
        return  self.getAlgorithmManager()

    def getSelectedOrders(self):
        return self.getCurrentInstance().getSelectedOrders()

    def getLayout(self):
        return self.Layout
      

    def getChecker(self):
        return self.Checker

    def getProducts(self):
        return self.Products
     
    #def getProductionOrders(self):
    #    return self.ProductionOrders

    def getAlgorithmSetting(self):
        return self.AlgorithmSetting 

    def getDemands(self):
        return self.ProductionOrders

##################################################################
    def ReadData(self):

        ##### R E S O U R C E S #####
        try: 
            self.getDataManager().ReadResources()
        except Exception as e:
            self.getSimulator().saveLog("ERROR: In read resources "+str(e)+".")

        for trailer in range(5):
            trlr = Trailer(5000,self.getSimulator(),self); 
            trlr.setAvailable(True)
            trlr.setLocation(self.getCentralInventory().getLocation())
            self.getResources().append(trlr)
        ##### R E S O U R C E S #####

        for res in self.getResources():
            if isinstance(res,Inventory):
                self.getSimulator().saveLog("Resource "+res.getType()+', id: '+str(res.getID())+", code"+res.getMachineCode()+"automated"+str(res.IsAutomated())+","+("" if res.getInputBuffer() == None else res.getInputBuffer().getName())+","+("" if res.getOutputBuffer() == None else res.getOutputBuffer().getName())+" created.")
            if isinstance(res,Machine) :
                self.getSimulator().saveLog("Resource "+res.getType()+', id: '+str(res.getID())+", code"+res.getMachineCode()+"automated"+str(res.IsAutomated())+", setup: "+str(res.getSetupTime())+","+("" if res.getInputBuffer() == None else res.getInputBuffer().getName())+","+("" if res.getOutputBuffer() == None else res.getOutputBuffer().getName())+" created.")
                 
            else:
                self.getSimulator().saveLog("Resource "+res.getType()+', id: '+str(res.getID())+" created.")

         ##### P R O D U C T I O N      O R D E R S  #####
        try: 
            self.getDataManager().ReadDemandFile() # production orders created...
        except Exception as e: 
            self.getSimulator().saveLog("ERROR: In reading demand file "+str(e)+".")
       ##### P R O D U C T I O N      O R D E R S  #####

        prodorders = []
        for prodordid,prodorder in self.getDemands().items():
            prodorders.append((prodorder.getDeadline(),prodorder))
            
        prodorders.sort(key=lambda x: x[0], reverse=False)

        for prorder in prodorders:
            self.getEDDOrders().append(prorder[1])
            

        return  
########################################################
    def fillCurrentInstance(self):  
      
        self.getSimulator().saveLog(">> Creating instance starts.. ")  

        self.getCurrentInstance().setInputDate(self.getInputDate())

     
        order_index = -1
        while (len(self.getCurrentInstance().getSelectedOrders()) <  self.getCurrentInstance().getNoOrders() ):
            order_index+=1
            if order_index >= len(self.getEDDOrders()):
                break

            self.getCurrentInstance().getSelectedOrders().append(self.getEDDOrders()[order_index])
            
        self.getSimulator().saveLog("REPORT:  Selected orders:  "+str(len(self.getCurrentInstance().getSelectedOrders()))+".")
        self.getSimulator().saveLog("REPORT:>> Creating instance finished.. ")      

   
        return 
#-----------------------------------------------------------------------------------------
    def activateCurrentInstance(self):

        # make sure all resources and their buffers are empty
        self.getSimulator().saveLog("REPORT: centrl inv None? "+str(self.getCentralInventory() == None))
        self.getCentralInventory().getOutputBuffer().getItems().clear()
        self.getCentralInventory().getInputBuffer().getItems().clear()

        self.getSimulator().saveLog("REPORT: Instance activation starts...")

        self.getSimulator().reset()


        for res in self.getResources():
            res.getItems().clear()
            if isinstance(res,Machine):
                res.getInputBuffer().getItems().clear()
                res.getOutputBuffer().getItems().clear()
                res.getSuspendedEvents().clear()
                res.getProgressList().clear()
                res.getProcessMatch().clear()
            if isinstance(res,Trailer):
                res.getItems().clear()
                res.setLocation(self.getCentralInventory().getLocation())
                

            if isinstance(res,Operator):
                res.setLocation(self.getCentralInventory().getLocation())
                res.getMyEvents().clear()
                
             
    
        try: 
            for prodorder in self.getSelectedOrders(): 
                #self.getSimulator().saveLog("REPORT: Instance activation demand ("+prodorder.getID()+"), items get created")
                prodorder.resetSimOperations()
                self.createDemandItems(prodorder,prodorder.getFinalProduct())
                #self.getSimulator().saveLog("REPORT: items in output buffer of inventory: "+str(len(self.getCentralInventory().getOutputBuffer().getItems())))
                

        except Exception as e:
            self.getSimulator().saveLog("ERROR in instance activation: "+str(e))


        return
#-----------------------------------------------------------------------------------------
#_____________________________________________________________________
    def createDemandItems(self,demand,product): # Physical products
        self.getSimulator().saveLog("Item creation starts")
        
        if len(product.getPredecessors()) == 0:

            mybatch = demand.createBatch() 
           
            for itm in range(demand.getQuantity()): 
                myitem = Item(demand,self.giveItemID())
                self.getCentralInventory().getOutputBuffer().getItems().append(myitem) 
                demand.getItems().append(myitem)
                mybatch.addItem(myitem)
                #########################################################################################################

            
            self.getCentralInventory().getOutputBuffer().getBatches().append(mybatch)
            self.getCentralInventory().getOutputBuffer().generateEvent(False) ############################################
            
            
            ############################################################################################################
        else:
            for preddemnd in demand.getDemandType().getPredecessors():
                self.createDemandItems(demand,preddemnd)
                

        buffer_data = {"BufferName": self.getCentralInventory().getOutputBuffer().getName(),"Machine":  self.getCentralInventory().getOutputBuffer().getMachine().getName() if  self.getCentralInventory().getOutputBuffer().getMachine()!= None else "Central Inventory","Time":self.getSimulator().getTime(),"No.Items":len(self.getCentralInventory().getOutputBuffer().getItems())}  
        self.getSimulator().getBufferData().append(buffer_data)

        return
#______________________________________________________________________
#################################################################################################################################################
    def applyShiftChange(self):
        avalable_res = [] 
        for res in self.getResources():  
            #self.getSimulator().saveLog(" REPORT: resource "+res.getName()+".")
            if isinstance(res,Trailer) or isinstance(res,Operator):
                if res.getLocation() != self.getCentralInventory().getLocation():
                    res.setLocation(self.getCentralInventory().getLocation())
                    if isinstance(res,Operator):
                        location_data = {"EntityName":res.getName(),"EntityID":res.getID(),"Time":self.getSimulator().getTime(),"LocationName":res.getLocation().getName(),"LocationID": (res.getLocation().getID() if res.getLocation()!= None else "-")}  
                        self.getSimulator().getLocationData().append(location_data)
                    
            if isinstance(res,Machine) or isinstance(res,Operator):
                res.setAvailable(self.getSimulator().getCurrentShift() in res.getAvailableShifts())
               
                res.setIdle(True)
                if res.isAvailable():
                    avalable_res.append(res.getName())
                    #self.getSimulator().saveLog(" REPORT: resource "+res.getName()+" is avaiable in shift change!")
                #else:
                    #self.getSimulator().saveLog(" REPORT: resource "+res.getName()+" is unavailable in shift change!")
                    
            else:
                res.setAvailable(True)
                res.setIdle(True)
        return
#################################################################################################################################################  
    def ProgressEvent(self,event):
        # case can be one of the following: "handle","start","suspend","restart","complete"
        debugtimes = []; debugeventids =[]; debugmachines = []; eventdicases =[]
     
        case = self.determineProgressCase(event)

        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids or (self.getSimulator().isDisplayMode() and (event in self.getSimulator().getDisplayEvents())):    
            self.reportEvent(event,case,"Beginning")
      
        if case == "Handle":  
            self.removeFromSchedule(event,self.getSimulator().getTime())
            if not self.checkNecessaryConditions(event,debugtimes,debugeventids):
                self.scheduleEvent(event,"Pending")
                return ## >>>> R  E  T  U  R   N: necessary conditions failed!

            if event.getProcessTime() == None: 
                event.sampleProcessTime(self)
  
            if not event.getEventType().isPreemptable(): 
                if  self.getSimulator().getTime()+event.getProcessTime() > self.getCurrentShiftEnd() - 1:
                    self.scheduleEvent(event,"Pending")
                    return ## >>>> R  E  T  U  R   N: non-preemtable event does not fit into current schedule!
     
        ######### MAKE NECESSARY DECISIONS  ########################################   
        
        casesuccess,success_decisions = self.makeCaseDecisions(event,case,debugtimes,debugeventids)

        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids or (self.getSimulator().isDisplayMode() and (event in self.getSimulator().getDisplayEvents())):    
            self.getSimulator().saveLog(" REPORT: "+str(event.getName())+str(event.getID())+", rcasesuccess: "+str(casesuccess)+", decs: "+str(success_decisions))       
  
        if not casesuccess: # backtrack the decisions
            if case == "Handle":
                self.scheduleEvent(event,"Pending")
               
            self.resetDecisions(event,success_decisions,debugtimes,debugeventids)  
            event.increaseDecisionWaitingTime()
            if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids or (self.getSimulator().isDisplayMode() and (event in self.getSimulator().getDisplayEvents())):
                self.reportEvent(event,case,"Returning handle no success")
            return  ## >>>> R  E  T  U  R   N: all required assignments could not be done!
    
        ##########################  H  A  N  D  L  E #########################
        if case == "Handle": 
            if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids or (self.getSimulator().isDisplayMode() and (event in self.getSimulator().getDisplayEvents())):    
                self.reportEvent(event,case,"XXX")           
            feasible,operator_move,bring_equipment = self.checkLogisticalEvents(event,success_decisions,debugtimes,debugeventids)

            if feasible:
                first_logistical = operator_move if (operator_move!= None) else (bring_equipment if bring_equipment != None else None)
                if first_logistical!= None: # logistical event necessary 
                    if event.getType() == "Loading" and isinstance(event.getEquipment(),Trailer):
                        feasible = self.checkEventChainTime(event) 
                       
                    if feasible:
                        self.scheduleEvent(first_logistical,first_logistical.getProgressList()[-1][1][1]) 
                else: # no logistical event
                    progress_step = self.getProgress(event)   
                    if progress_step[1] > progress_step[0]: 
                        event.getProgressList().append((event.getResource(),progress_step)) 
                        self.scheduleEvent(event,progress_step[0]) # schedule progress start
                    else:
                        if progress_step[1] == progress_step[0]: 
                            feasible = False
            if feasible:
                self.removeFromSchedule(event,"Pending")    
            else:
                event.getLogisticalEvents().clear(); self.resetDecisions(event,success_decisions,debugtimes,debugeventids)
                event.increaseDecisionWaitingTime()
                self.scheduleEvent(event,"Pending");  return  ## >>>> R  E  T  U  R   N
        ##########################  H  A  N  D  L  E #########################

     
        ##########################  S  T  A  R  T  #########################
        if case == "Start":
            if event.getType() == "Unloading" and (isinstance(event.getEquipment(),Machine)):
                if not event.getItems()[0] in event.getFromLocation().getItems():
                    self.getSimulator().saveLog(" ERROR: start "+str(event.getName())+"("+str(event.getID())+") but first item not in from-location!!! "+str(event.getLocation().getName())) 
                
            if event.getType() == "Transport":               
                if not event.getItems()[0] in event.getEquipment().getItems():
                    self.getSimulator().saveLog(" ERROR: transport event "+event.getName()+"("+str(event.getID())+") first item is not in equipment!!") 
        ##########################  S  T  A  R  T  #########################

    
        ##########################  S  U  S  P  E  N  D  #########################
        if case == "Suspend": 

            ####  SIMSTART SUCCESSOR ###  event will be handled in the next shift and at restart the successor restart         
            if isinstance(event.getResource(),Operator): 
                event.setResource(None)
            self.removeFromSchedule(event,self.getSimulator().getTime())
            if self.getSimulator().getTime() == self.getCurrentShiftEnd():
                self.scheduleEvent(event,self.getSimulator().getTime()+1)
            else:
                self.scheduleEvent(event,"Pending")
         ##########################  S  U  S  P  E  N  D  #########################

        ##########################  C  O  M  P  L  E  T  E  #########################
        if case == "Complete": 
            self.removeFromSchedule(event,event.getProgressList()[-1][1][1]) # remove the event from queue
            self.makeCompletionUpdates(event,debugtimes,debugeventids,debugmachines)  
        ##########################  C  O  M  P  L  E  T  E  #########################
        

        #########################  (R  E -) S  T  A  R  T    #########################
        if case in ["Start","Restart"]:  # schedule progress step end   
            self.removeFromSchedule(event,event.getProgressList()[-1][1][0]); self.scheduleEvent(event,event.getProgressList()[-1][1][1])
      #########################  (R  E -) S  T  A  R  T    #########################

       #################################### P  R  E  C  E  D  E  N  C  E ###############################
        if event.getType() != "Logistical":
            self.checkPrecedence(event,case,debugtimes,debugeventids)    
        else: # event is logistical
            successor_event = event.getSuccessor() 
            if case == "Complete":    
                if successor_event.getType() != "Logistical": #  OPrMove -> Event   OR   BringEquip->Event, schedule the re/start of the event
                    progress_start,progress_end = self.getProgress(successor_event)
                    if progress_end - progress_start > 0: 
                        successor_event.getProgressList().append((successor_event.getResource(),(progress_start,progress_end)))
                        self.scheduleEvent(successor_event,progress_start)
                    else:
                        if progress_end == progress_start: 
                            self.scheduleEvent(successor_event,"Pending")
                    for logev in successor_event.getLogisticalEvents():
                        successor_event.getLogisticalEvents().remove(logev)      
                else:
                    # OPrMove -> BringEquip
                    self.scheduleEvent(successor_event,successor_event.getProgressList()[-1][1][1])
        #################################### P  R  E  C  E  D  E  N  C  E ###############################
        
        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids or ((event.getID(),case) in eventdicases) or (self.getSimulator().isDisplayMode() and (event in self.getSimulator().getDisplayEvents())):
            self.reportEvent(event,case,"End")
            

        return
###############################################################################################################################################

    def getProgress(self,event):
        progress_start = self.getSimulator().getTime(); 
        progress_end = progress_start+(event.getProcessTime()-event.getTotalProgress())

        if event.getEventType().isPreemptable():
            progress_end = min(progress_end,self.getCurrentShiftEnd()-1)

        return progress_start,progress_end  
###################################################################################################################################################
    def getProgressStep(self,event,step_start):

        step_end = step_start+(event.getProcessTime() - event.getTotalProgress())
        if event.getEventType().isPreemptable():
            step_end = min(step_end,self.getCurrentShiftEnd()-1) 
       
        return (step_start,step_end)
###################################################################################################################################################
    def scheduleEvent(self,event,schtime):
        if not schtime in self.getSimulator().getEventQueue():
            self.getSimulator().getEventQueue()[schtime] = []
                                
        if not event in self.getSimulator().getEventQueue()[schtime]:   
            self.getSimulator().getEventQueue()[schtime].append(event) 

        return 
###################################################################################################################################################
    def removeFromSchedule(self,event,schtime):

        if schtime in self.getSimulator().getEventQueue():
            if event in self.getSimulator().getEventQueue()[schtime]:
                self.getSimulator().getEventQueue()[schtime].remove(event)   

        return 
###################################################################################################################################################  
    def checkPrecedence(self,event,case,debugtimes,debugeventids):

        for successor_type,precedence_type in event.getEventType().getSuccessorDict().items():

            if (case == "Complete" and precedence_type == "Finish to Start"):
 
                successor_event = ExecEvent(None,None,successor_type)
                self.applyPrecedence(event,successor_event,successor_type)

                event.setFinishToStartSuccessor(successor_event)
                successor_event.setFinishToStartPredecessor(event)

                if (successor_event.getEquipment() == None) or (successor_event.getResource() == None): 
                    self.scheduleEvent(successor_event,"Pending")
  
                else: # now progress step can be determined
                    if successor_event.getType() == "Transport": 
                        if successor_event.getToLocation()== None:
                            decision_type = "Select Destination"
                            algname = self.getAlgorithmSetting()[successor_event.getName()][decision_type]
                            algfunction = self.getProductionAlgManager().getDecisionAlgorithms()[decision_type][algname]
                            alg_return = algfunction(event)
                            if alg_return!= None:
                                successor_event.setToLocation(alg_return.getInputBuffer())
     
                    successor_event.sampleProcessTime(self); proctime = successor_event.getProcessTime() 
                    successor_start = self.getSimulator().getTime(); successor_end = successor_start+proctime

                    if successor_event.getEventType().isPreemptable():
                        successor_end = min(successor_end,self.getCurrentShiftEnd()-1) 
                    else:
                        if successor_end > self.getCurrentShiftEnd():
                            successor_start = self.getCurrentShiftEnd() # check handling in the next shift
                            successor_end = successor_start # zero progress step

                    if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                        self.getSimulator().saveLog(" REPORT: successor "+successor_event.getName()+"-"+str(successor_event.getID())+" has progress "+str((successor_start,successor_end))) 

                    if (successor_end - successor_start > 0): 
                        progress_step = (successor_start,successor_end)
                            
                        if successor_event.checkAllAssigned("Handle"): # successor can have progress step..
                            successor_event.getProgressList().append((successor_event.getResource(),progress_step))
                            self.scheduleEvent(successor_event,successor_start)  
                        else:
                            self.scheduleEvent(successor_event,"Pending")
                    else:
                        if successor_end == successor_start: 
                            self.scheduleEvent(successor_event,"Pending")

        return 


####################################################################################################################################################
    def applyPrecedence(self,event,successor_event,successor_type):

        precedenceinfo = event.getEventType().getPrecendenceDict()[successor_type.getName()]

        # setEquipment
        if 'Equipment' in precedenceinfo: #  TL->TT, TT->TU, MS->Ml, ML->Proc
            successor_event.setEquipment(event.getEquipment())
        if 'FromLocation->Equipment' in precedenceinfo: # Proc->MU
            successor_event.setEquipment(event.getFromLocation())

        if event.getName() == "Machine Unloading":
            if event.getEquipment() == None:
                self.getSimulator().saveLog(" REPORT: event: "+str(event.getName())+str(event.getID())+", equip none $$$$$$$$$$$$ ") 
                

        if 'Processor' in precedenceinfo: # ML->MProc
            event_machine = event.getEquipment() 

            if event in event_machine.getProcessMatch():
                processor = event_machine.getProcessMatch()[event]
                del event_machine.getProcessMatch()[event]
                event_machine.getProcessMatch()[successor_event] = processor
                successor_event.setProcessor(processor)

        
            
                

        # setResource 
        if 'Resource' in precedenceinfo: # TL->TT,  TT->TU 
            successor_event.setResource(event.getResource())
            if event.getResource() == None:
                self.getSimulator().saveLog(" REPORT: successor: "+str(event.getName())+str(event.getID())+", resource none ") 
            event.getResource().setIdle(False)
        if 'Equipment->Resource' in precedenceinfo: # ML->Proc
            successor_event.setResource(event.getEquipment())

        if 'Items' in precedenceinfo:
            for item in event.getItems():
                successor_event.getItems().append(item)

        if 'Batch' in precedenceinfo:
            successor_event.setBatch(event.getBatch())
           
                
        if 'Item Reservation' in precedenceinfo: # MS -> ML
            for item in event.getItems():
                if item.getReservedEvent() == event:
                    item.setReservedEvent(successor_event)
            

        # set FromLocation: 
        if "FromLocation" in precedenceinfo: # TL->TT, Proc->MU
            successor_event.setFromLocation(event.getFromLocation())
        if "EquipmentInput->FromLocation" in precedenceinfo: #  MS->ML
            successor_event.setFromLocation(event.getEquipment().getInputBuffer())
        if 'ToLocation->FromLocation' in precedenceinfo: # ML -> Proc
            successor_event.setFromLocation(event.getToLocation())
        if 'Equipment->FromLocation' in precedenceinfo: # TT->TU
            successor_event.setFromLocation(event.getEquipment())
       
            
                        
        # set ToLocation:    
        if 'ToLocation' in precedenceinfo: # TT->TU
            successor_event.setToLocation(event.getToLocation())
        if 'Equipment->ToLocation' in precedenceinfo:  # MS->ML
            successor_event.setToLocation(event.getEquipment())
        if 'EquipmentOutput->ToLocation' in precedenceinfo: # Proc->MU
            successor_event.setToLocation(event.getEquipment().getOutputBuffer())


        return
                      
###############################################################################################################################################
    def reportEvent(self,event,case,stage):

        self.getSimulator().saveLog(" REPORT: _________________________________________________________________________________")
        self.getSimulator().saveLog(" REPORT: event: "+str(event.getName())+"("+str(event.getID())+")-["+(str(event.getItems()[0].getID())+"-"+str(event.getItems()[-1].getID()) if len(event.getItems())> 0 else '-')+"], case: "+case+", stage: "+stage) 
        self.getSimulator().saveLog(" REPORT: @ "+(event.getLocation().getName() if event.getLocation() != None else "No loc, ")+"| ("+(event.getFromLocation().getName() if event.getFromLocation()!=None else "")+")->("+(event.getToLocation().getName() if event.getToLocation()!=None else "")+")") 
        self.getSimulator().saveLog(" REPORT: Equipment: "+(event.getEquipment().getName() if event.getEquipment() != None else "None")+", Resource: "+(event.getResource().getName() if event.getResource() != None else "None")+(", Processor: "+str(event.getProcessor()) if event.getProcessor() != None else " ")) 
        self.getSimulator().saveLog(" REPORT: Active Operation: "+("No item " if len(event.getItems())==0 else (event.getItems()[0].getActiveOperation().getName() if event.getItems()[0].getActiveOperation()!= None else "No act opr"))) 
        self.getSimulator().saveLog(" REPORT: Processing Progress: "+str(["("+str(x[1][0])+"-"+str(x[1][1])+")" for x in event.getProgressList()])+", Total progress: "+str(event.getTotalProgress())+", Procestime: "+str(event.getProcessTime() if event.getProcessTime()!= None else "ProcTime None!" )) 
        
        if event.getSimStartSuccessor()!=None or event.getSimCompletionSuccessor()!= None or event.getFinishToStartSuccessor()!=None:
            successor = event.getSimStartSuccessor() if event.getSimStartSuccessor()!=None else None
            if successor == None:
                successor = event.getSimCompletionSuccessor() if event.getSimCompletionSuccessor()!=None else None
                if successor == None:
                    successor = event.getFinishToStartSuccessor() if event.getFinishToStartSuccessor()!=None else None
                
            self.getSimulator().saveLog(" REPORT: "+("| SimStartSuccessor : " +event.getSimStartSuccessor().getName()+"("+str(event.getSimStartSuccessor().getID())+")" if event.getSimStartSuccessor()!=None else '')+("| SimCompletionSuccessor: "+event.getSimCompletionSuccessor().getName()+"("+str(event.getSimCompletionSuccessor().getID())+"), " if event.getSimCompletionSuccessor()!= None else '')+("| FinishtoStart Successor: "+event.getFinishToStartSuccessor().getName()+"("+str(event.getFinishToStartSuccessor().getID())+"), " if event.getFinishToStartSuccessor()!=None else '')+(",  Progress: "+str(["("+str(x[1][0])+"-"+str(x[1][1])+")" for x in successor.getProgressList()])+", Total progress: "+str(successor.getTotalProgress())+", Procestime: "+str(successor.getProcessTime() if successor.getProcessTime()!= None else "ProcTime None!" ) if successor != None else ""))

        if len(event.getLogisticalEvents()) > 0:
            self.getSimulator().saveLog(" REPORT: logistical events "+str([str(o.getName())+"("+str(o.getID())+")" for o in event.getLogisticalEvents()])) 
        self.getSimulator().saveLog(" REPORT: Pending: "+str(event in self.getSimulator().getEventQueue()["Pending"]))


        self.getSimulator().saveLog(" REPORT: _________________________________________________________________________________")
        return
################################################################################################################################################
    def determineProgressCase(self,event):
        
        case = "Handle" # default   
        
        if event.getTotalProgress() > 0:
            if (self.getSimulator().getTime() == event.getProgressList()[-1][1][0]):
                case = "Start" if len(event.getProgressList()) == 1 else "Restart"     
            if (self.getSimulator().getTime() == event.getProgressList()[-1][1][1]):
                if event.getTotalProgress() < event.getProcessTime():
                    case = "Suspend"
                else:
                    case = "Complete"
        
        return case
#######################################################################################################################################
    def makeCaseDecisions(self,event,case,debugtimes,debugeventids):
        casesuccess = True; success_decisions = []       

       
        if case in event.getEventType().getDecisionsDict():
           
            for decision_type in event.getEventType().getDecisionsDict()[case]:
                if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                    self.getSimulator().saveLog(" REPORT: decision_type "+decision_type) 
                    if event.getType() == "Loading":
                        select_dict = dict();orders = []
                        event_place = event.getFromLocation()  
                        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                            self.getSimulator().saveLog(" REPORT: items "+str(len(event_place.getItems()))+", cap "+str(event_place.getCapacity())) 
                    if event.getType() == "Setup":
                        event_place = event.getEquipment().getInputBuffer()
                        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                            self.getSimulator().saveLog(" REPORT: items "+str(len(event_place.getItems()))+", cap "+str(event_place.getCapacity())) 
                #if decision_type == "Assign Processor": 
                #    if event.getProcessor()!= None:
                #        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                #            self.getSimulator().saveLog(" REPORT: assign processor continues..............") 
                #        continue
                if decision_type == "Select Items": 
                    if len(event.getItems()) > 0:
                        continue
                if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                    self.getSimulator().saveLog(" REPORT: decision_type 2"+decision_type+", event in settings "+str(event.getName() in self.getAlgorithmSetting())+", decision type in settings? "+str(decision_type in self.getAlgorithmSetting()[event.getName()])) 
                algname = self.getAlgorithmSetting()[event.getName()][decision_type] 
                if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                    self.getSimulator().saveLog(" REPORT: decision_type 3"+decision_type) 
                alg_return = self.getProductionAlgManager().getDecisionAlgorithms()[decision_type][algname](event) 
                if alg_return!= None:
                    if decision_type == "Select Items":
                        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                            self.getSimulator().saveLog(" REPORT: return "+str(len(alg_return))) 
                        for item in alg_return:
                            event.getItems().append(item)
                            # Claim only the selected items, for both loading and setup.
                            item.setReservedEvent(event)
                    if decision_type == "Assign Processor":  
                        event.getEquipment().getProcessMatch()[event] = alg_return 
                        event.setProcessor(alg_return)
                    if decision_type == 'Select Destination': 
                        event.setToLocation(alg_return.getInputBuffer())
                    if decision_type == "Assign Equipment":       
                        event.setEquipment(alg_return); event.setToLocation(alg_return) 
                        alg_return.setIdle(False)
                    if decision_type == "Assign Resource": 
                        event.setResource(alg_return) 
                        alg_return.setIdle(False)   
                    success_decisions.append(decision_type)
                else:
                    if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                        self.getSimulator().saveLog(" REPORT: failed decision"+str(decision_type)) 
                    casesuccess = False; break 
        return casesuccess,success_decisions
############################################################################################################################
    def resetDecisions(self,event,success_decisions,debugtimes,debugeventids):

        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
            self.getSimulator().saveLog("REPORT: **** resetting decisions for event "+event.getName()+"("+str(event.getID())+"), decisions: "+str(success_decisions))
    
        for decision_type in success_decisions:
       
            if decision_type == "Assign Equipment":
                event.getEquipment().setIdle(True)
                if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                    self.getSimulator().saveLog("REPORT: **** event "+event.getName()+"("+str(event.getID())+"), equipment is made NONE NONE..")
                event.setEquipment(None)  
                
            if decision_type == "Assign Resource":
                event.getResource().setIdle(True)
                event.setResource(None)
            if decision_type == "Select Items":
                # The request stays pending, so keep its open reservation for a retry.
                for item in event.getItems():
                    item.setReservedEvent(None)
                event.getItems().clear()
   

        return
############################################################################################################################
    def checkLogisticalEvents(self,event,success_decisions,debugtimes,debugeventids):
        
        feasible = True; operator_move = None; bring_equipment = None; OprMovPT = 0   
        if event.getEquipment() == None:
            self.getSimulator().saveLog("REPORT: event : "+event.getName()+"("+str(event.getID())+")"+" has on equip ") 
        equipment_onlocation = (event.getEquipment().getLocation() == event.getLocation())            
        resource_onlocation =  (event.getResource().getLocation() == event.getLocation())

        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
            self.getSimulator().saveLog("REPORT: event : "+event.getName()+"("+str(event.getID())+")"+", res on loc? "+str(resource_onlocation)+", equip on loc? "+str(equipment_onlocation)) 

        if not equipment_onlocation:
            
            bring_equipment = ExecEvent(event.getEquipment().getLocation(),event.getLocation(),self.getEventTypes()["Bring Equipment"])
            bring_equipment.sampleProcessTime(self)

            event.getLogisticalEvents().append(bring_equipment)
       
            if event.getResource().getLocation() != event.getEquipment().getLocation():
                operator_move = ExecEvent(event.getResource().getLocation(),event.getEquipment().getLocation(),self.getEventTypes()["Operator Move"])
                operator_move.setEquipment(None);operator_move.setResource(event.getResource())
                operator_move.sampleProcessTime(self); OprMovPT = operator_move.getProcessTime()
                event.getLogisticalEvents().append(operator_move)
            
            ###############################################################################################
            if self.getSimulator().getTime()+OprMovPT+bring_equipment.getProcessTime() > self.getCurrentShiftEnd()-1:
                if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                    if operator_move != None:
                        self.getSimulator().saveLog("REPORT: ******** Operator move + bring equipment) cannot be finished in same shift" )
                    else:
                        self.getSimulator().saveLog("REPORT: ******** bring equipment) cannot be finished in same shift" )
                feasible = False         
            else:  
                bring_equipment.setEquipment(event.getEquipment()); bring_equipment.setResource(event.getResource())
                bring_equipment.setSuccessor(event)
                
                if operator_move != None:
                    opr_progress_step = (self.getSimulator().getTime(),self.getSimulator().getTime()+OprMovPT)
                    operator_move.getProgressList().append((operator_move.getResource(),opr_progress_step))
                    operator_move.setSuccessor(bring_equipment)
                    
                progress_step = (self.getSimulator().getTime()+OprMovPT,self.getSimulator().getTime()+OprMovPT+bring_equipment.getProcessTime())
                                
                if self.getSimulator().getTime() in debugtimes:
                    self.getSimulator().saveLog("REPORT: bring_equipment process time: "+str(bring_equipment.getProcessTime())+", prog step "+str(progress_step)+" Opr Move none? "+str(operator_move == None))

                bring_equipment.getProgressList().append((bring_equipment.getResource(),progress_step))

                            
        # Only operator move needs to be scheduled
        if not resource_onlocation and equipment_onlocation:      
            operator_move = ExecEvent(event.getResource().getLocation(),event.getLocation(),self.getEventTypes()["Operator Move"])
            operator_move.setEquipment(None); operator_move.setResource(event.getResource())
            operator_move.setSuccessor(event); operator_move.sampleProcessTime(self)
            event.getLogisticalEvents().append(operator_move)
            
            if self.getSimulator().getTime()+operator_move.getProcessTime() > self.getCurrentShiftEnd()-1:
                feasible = False
            else: 
                progress_step = (self.getSimulator().getTime(),min(self.getSimulator().getTime()+operator_move.getProcessTime(),self.getCurrentShiftEnd()-1))
                operator_move.getProgressList().append((operator_move.getResource(),progress_step))

        if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
            self.getSimulator().saveLog("REPORT: logistical events : "+str(len(event.getLogisticalEvents()))) 
      
        return feasible,operator_move,bring_equipment

#################################################################################################################################       
    def makeCompletionUpdates(self,event,debugtimes,debugeventids,debugmachines):

      # update execution data of event...
        progrss_steps = ""; step_id = 0
        progress_step_resources = []
        for res,prstep in event.getProgressList():
            stp_strt = self.getSimulator().checkRealTime(prstep[0]).strftime("%Y-%m-%d %H:%M:%S")
            stp_end = self.getSimulator().checkRealTime(prstep[1]).strftime("%Y-%m-%d %H:%M:%S")
            step = "["+str(stp_strt)+"-"+str(stp_end)+"]"
            progrss_steps+=("" if step_id == 0 else "~")+step
            progress_step_resources.append((step, "-" if res is None else res.getName()))
            step_id+=1
                
    
        ev_items = (str(event.getItems()[0].getID())+"~"+str(event.getItems()[-1].getID()) if len(event.getItems())>0 else '-')

        if (event.getType() == "Unloading") and isinstance(event.getEquipment(),Machine):
            opr_completion = self.getSimulator().getRealTime()
            if event.getFinishToStartPredecessor() != None: 
                event.getFinishToStartPredecessor().getOperation().setCompletion(opr_completion) # COMPLETION
            event.getItems()[0].getDemand().getSimExecData()[-1]["Work Orders/End"] = opr_completion.strftime("%Y-%m-%d %H:%M:%S")
            

        opname = "-"; demandid = '';eventprod = '';prodid = '';qunatity = ''
        deadline= '';reference = '';workcnt = '';workcntid = '';expduration = '';eventstrt = ''; tardy = '';lateness = ''
        oprorder = '';processmach = ''
        
       
        if (event.getType() == "Processing"): #or (event.getType() == "Loading" and isinstance(event.getToLocation(),Machine)):
            if len(event.getItems()) > 0:
                if event.getItems()[0].getActiveOperation()!= None: 
                    opname = event.getItems()[0].getActiveOperation().getReferenceName()
                    oprorder = event.getItems()[0].getActiveOperation().getSequenceOrder()
                    demandid = event.getItems()[0].getActiveOperation().getDemand().getID()
                    eventprod = event.getItems()[0].getActiveOperation().getDemand().getFinalProduct().getName()
                    prodid = event.getItems()[0].getActiveOperation().getDemand().getFinalProduct().getID()
                    qunatity = event.getItems()[0].getActiveOperation().getDemand().getQuantity()
                    deadline = event.getItems()[0].getActiveOperation().getDemand().getDeadline()
                    reference = event.getItems()[0].getActiveOperation().getDemand().getReference()
                    workcnt = event.getItems()[0].getActiveOperation().getName()
                    workcntid = event.getItems()[0].getActiveOperation().getAlternativeResources()[0].getID()
                    expduration = event.getItems()[0].getActiveOperation().getProcessTime()
                    processmach = event.getEquipment().getName()
                    event.setOperation(event.getItems()[0].getActiveOperation())

                    

                    eventstrt = event.getProgressList()[0][1][0] if event.getFinishToStartPredecessor()== None else event.getFinishToStartPredecessor().getProgressList()[0][1][0]

                    event.getOperation().setStart(self.getSimulator().checkRealTime(eventstrt)) # START
                    event.getOperation().setProcessMachine(event.getEquipment())
                    
                    eventstrt =  self.getSimulator().checkRealTime(eventstrt).strftime("%Y-%m-%d %H:%M:%S")

       

        eventdate =  self.getSimulator().getRealTime().strftime("%Y-%m-%d %H:%M:%S")

        if event.getType() == "Unloading":
            if event.getLocation().getName() == "CentralBuffer_Location":
                if len(event.getItems()) > 0:
                    demandid = event.getItems()[0].getDemand().getID()
                    eventprod = event.getItems()[0].getDemand().getFinalProduct().getName()
                    prodid = event.getItems()[0].getDemand().getFinalProduct().getID()
                    qunatity = event.getItems()[0].getDemand().getQuantity()
                    deadline = event.getItems()[0].getDemand().getDeadline()
                    reference = event.getItems()[0].getDemand().getReference()
                    workcnt = "Central Inventory"
                    workcntid = "Central Inventory Input"
                    tardy = (self.getSimulator().getRealTime() > deadline)
                    lateness = str((self.getSimulator().getRealTime()-event.getItems()[0].getDemand().getDeadline()).days)
                    
          
        execution_data = {
            "EventName":event.getName(),
            "EventID":event.getID(),
            "ProgressSteps":progrss_steps,
            "_ProgressStepResources":progress_step_resources,
            "ID":demandid,
            "Product":eventprod,
            "Product/ID":prodid,
            "Quantity To Produce":qunatity,
            "Deadline":deadline,
            "Reference":reference,
            "Work Orders/Work Center":workcnt,
            "Work Orders/Work Center/ID":workcntid,
            "Processing Machine":processmach,
            "Work Orders/Operation":opname,
            "Operation Order": oprorder,
            "Work Orders/Expected Duration":expduration,
            "Work Orders/Start":eventstrt,
            "Work Orders/End":eventdate,
            "Work Orders/Status":"Sim-Scheduled",
            "Tardy":tardy,
            "Lateness (days)":lateness,
            "Items":ev_items,
            "Resource":("-" if event.getResource() == None else event.getResource().getName()),
            "Equipment":("-" if event.getEquipment() == None else event.getEquipment().getName()),
            "Location":event.getLocation().getName(),"SimTime":self.getSimulator().getTime(),"Date":eventdate
        }


        if len(event.getItems()) > 0:
            event.getItems()[0].getDemand().getSimExecData().append(execution_data)
        self.getSimulator().getExecutionData().append(execution_data)
        

    
        if event.getResource()!= None: 
            if isinstance(event.getResource(),Operator):
                # "EntityName","EntityID","Time","LocationName","LocationID"
                location_data = {"EntityName":event.getResource().getName(),"EntityID":event.getResource().getID(),"Time":self.getSimulator().getTime(),"LocationName":event.getResource().getLocation().getName(),"LocationID": (event.getResource().getLocation().getID() if event.getResource().getLocation()!= None else "-")}  
                self.getSimulator().getLocationData().append(location_data)
          

      
    # update operation status in case machine processing
        if event.getType() == "Processing":
            if len(event.getItems()) > 0:
                  
                if event.getItems()[0].getActiveOperation() != None: 
                    event.getItems()[0].getActiveOperation().setSimFinished()
              
                if event in event.getEquipment().getProcessMatch():
                    del event.getEquipment().getProcessMatch()[event]
                  

    # update operation status in case machine processing

        if event.getType() == "Transport":
            event.getEquipment().setLocation(event.getToLocation().getLocation())
            event.getResource().setLocation(event.getToLocation().getLocation())
            
        if event.getName() == "Operator Move":
            #self.getSimulator().saveLog("REPORT: event resource set location: "+str(event.getToLocation().getName()))   
            event.getResource().setLocation(event.getToLocation())
            #self.getSimulator().saveLog("REPORT: event resource  location: "+str(event.getResource().getLocation().getName()))   

        if event.getName() == "Bring Equipment":
            event.getResource().setLocation(event.getToLocation())
            event.getEquipment().setLocation(event.getToLocation())


        if event.getType() in ["Loading","Unloading"]:
          
            for myitem in event.getItems():   
                event.getFromLocation().getItems().remove(myitem)
                event.getToLocation().getItems().append(myitem)
                myitem.setReservedEvent(None)
                # Arrival starts a new stage; its buffer may now request the next event.
                myitem.setReserved(False)
            if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                self.getSimulator().saveLog("REPORT: from location items  "+str(len(event.getFromLocation().getItems())))


            if isinstance(event.getFromLocation(),Buffer):
                fromloc = event.getFromLocation()
                buffer_data = {"BufferName":fromloc.getName(),"Machine": fromloc.getMachine().getName() if fromloc.getMachine()!= None else "Central Inventory","Time":self.getSimulator().getTime(),"No.Items":len(fromloc.getItems())}  
                self.getSimulator().getBufferData().append(buffer_data)
                
            if isinstance(event.getToLocation(),Buffer): 
                toloc = event.getToLocation()
                buffer_data = {"BufferName":toloc.getName(),"Machine": toloc.getMachine().getName() if toloc.getMachine()!= None else "Central Inventory","Time":self.getSimulator().getTime(),"No.Items":len(toloc.getItems())}  
                self.getSimulator().getBufferData().append(buffer_data)

            
            if event.getType() == "Loading":
                event.getFromLocation().generateEvent(self.getSimulator().getTime() in debugtimes) # TL: Outputbuffer triggers Trailer loading
    
            if event.getType() == "Unloading":
                if isinstance(event.getFromLocation(),Machine):
                    if event.getFromLocation().getName() != "OUT - Outsourced activity_(OUT - Outsourced)":
                        event.getFromLocation().getInputBuffer().generateEvent(self.getSimulator().getTime() in debugtimes) # MU: triggers Machine Setup
                if self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids:
                    self.getSimulator().saveLog("REPORT: About to generate event at "+event.getToLocation().getName()+" items "+str(len(event.getToLocation().getItems())))
                event.getToLocation().generateEvent(self.getSimulator().getTime() in debugtimes or event.getID() in debugeventids)  # MU: Outputbuffer triggers Trailer loading
            
            event.getEquipment().setIdle(True)


        if event.getType() != "Logistical":
            event.getResource().setIdle(True)
        
      
  
        return 
#######################################################################################################################################################

#########################################################################################################################
    def writeData(self):


        event_df = pd.DataFrame(columns=["ID","Product","Product/ID","Quantity To Produce","Deadline","Reference","Work Orders/Work Center","Work Orders/Work Center/ID","Processing Machine","Work Orders/Operation","Operation Order","Work Orders/Expected Duration","Work Orders/Start","Work Orders/End","Work Orders/Status","Tardy","Lateness (days)","EventName","EventID","ProgressSteps","Items","Resource","Equipment","Location","SimTime","Date"])

        insdict = self.getCurrentInstance().getDescriptionDict()

        instance_df = pd.DataFrame(newdict.items(), columns=["Property","Value"])
        instance_df.to_csv(os.path.join("..", "data", "simulation",self.getCurrentInstance().printInstance()+".csv"),index = False)


        event_rows = []
        for eventdata in self.getSimulator().getExecutionData():
            step_resources = eventdata["_ProgressStepResources"]
            if not step_resources:
                event_rows.append(eventdata)
            else:
                for step,resource in step_resources:
                    step_data = eventdata.copy()
                    step_data["ProgressSteps"] = step
                    step_data["Resource"] = resource
                    event_rows.append(step_data)
        event_df = pd.DataFrame(event_rows, columns=event_df.columns)


        inputdate = ""
        if self.inputdate !=None:
            inputdate = str(self.inputdate.date())

        consdate = (datetime.now()).date()

        source_directory = '/content/'
            
        if not self.getSimulator().getController().isOnline(): 
            event_df.to_csv(os.path.join("..", "data", "simulation",self.getCurrentInstance().printInstance()+"_"+str(inputdate)+"_EventExecutionData_"+str(consdate)+".csv"), index=False)
        else:  
            event_df.to_csv(source_directory+'/'+self.getCurrentInstance().printInstance()+"_"+str(inputdate)+"_EventExecutionData_"+str(consdate)+".csv") 


        location_df = pd.DataFrame(columns=["EntityName","EntityID","Time","LocationName","LocationID"])

        location_df = pd.DataFrame(list(self.getSimulator().getLocationData()), columns=location_df.columns)
        

        if not self.getSimulator().getController().isOnline(): 
            location_df.to_csv(os.path.join("..", "data", "simulation", "LocationData.csv"), index=False)
        else:
            location_df.to_csv(source_directory+'/'+"LocationData.csv")


        buffer_df = pd.DataFrame(columns=["BufferName","BufferID","Machine","Time","No.Items"])

      
        buffer_df = pd.DataFrame(list(self.getSimulator().getBufferData()), columns=buffer_df.columns)


        if not self.getSimulator().getController().isOnline(): 
            buffer_df.to_csv(os.path.join("..", "data", "simulation", "BufferData.csv"), index=False)
        else:
            buffer_df.to_csv(source_directory+'/'+"BufferData.csv")

        return
#########################################################################################################################
    def checkEventChainTime(self,event):

         # now check the successors of the event in the event chain.
        current_event = event; successor_event = None; preemptable = False
        totaltime = 0

        for logevent in event.getLogisticalEvents():
            totaltime+=logevent.getProcessTime()

        if not event.getEventType().isPreemptable():
            totaltime+= event.getProcessTime()
            while (current_event!= None) and (not preemptable):
                for successor_type,precedence_type in current_event.getEventType().getSuccessorDict().items():
                    if precedence_type == "Finish to Start": # this is only for transport events for now
                        successor_event = ExecEvent(None,None,successor_type)
                        self.applyPrecedence(current_event,successor_event,successor_type)
                        if successor_event.getFromLocation()!= None:
                            if successor_event.getToLocation() == None: 
                                if successor_event.getName() in self.getAlgorithmSetting():
                                    mydecision_type = "Select Destination"
                                    if mydecision_type in self.getAlgorithmSetting()[successor_event.getName()]:
                                        algname = self.getAlgorithmSetting()[successor_event.getName()][mydecision_type]
                                        algfunction = self.getProductionAlgManager().getDecisionAlgorithms()[mydecision_type][algname]
                                        alg_return = algfunction(successor_event)
                                        if alg_return!= None:
                                            successor_event.setToLocation(alg_return.getInputBuffer())
    
                            if successor_event.getToLocation() != None: 
                                successor_event.sampleProcessTime(self)
                                if not successor_event.getEventType().isPreemptable():
                                    totaltime+=successor_event.getProcessTime()
                                else:
                                    preemptable = True
                                    totaltime+=1
                                break # for successordict
                                 
                current_event = successor_event; successor_event = None
        else:
            totaltime+=1
                    
       
        if self.getSimulator().getTime()+totaltime > self.getCurrentShiftEnd()-1:
            return False
        
        return True
#########################################################################################################################
    def checkNecessaryConditions(self,event,debugtimes,debugeventids):

      
        if event.getType() == "Setup":
            if event.getEquipment().getNoProcessors() == 1:
                if len(event.getEquipment().getItems()) > 0: 
                    return False
        if event.getType() == "Unloading" and event.getEquipment()!=None and len(event.getItems()) > 0:
            if event.getEquipment().getNoProcessors() == 1:
                if not event.getItems()[0] in event.getEquipment().getItems(): 
                    return False


        if event.getType() == "Loading" and event.getEquipment()!=None:
            if isinstance(event.getEquipment(),Machine):
                if event.getEquipment().getNoProcessors() == 1:
                    if len(event.getEquipment().getItems()) > 0: 
                        return False

        return True
#############################################################################################################
    def writeDataOutPut(self,algorithm,reportdict):


        report_df= pd.DataFrame(columns=["Topic","Object","Text"])

        for topic,text in reportdict.items():
            report_line = {"Topic":topic,"Object":text[0],"Text":text[1]}
            report_df.loc[len(report_df)] = report_line




        TBRM_df= pd.DataFrame(columns=["ID","Product","Product/ID","Quantity To Produce","Deadline","Reference","Work Orders/Work Center","Work Orders/Work Center/ID","Processing Machine","Work Orders/Operation","Operation Order","Work Orders/Expected Duration","Work Orders/Start(ORG)","Work Orders/Start","Work Orders/End(ORG)","Work Orders/End","Work Orders/Status","Tardy","Lateness (days)"])

            
        startday = self.getSimulator().getStartDay()

        TBRM_rows = []
        try: 
            for prodordid,prodorder in self.getDemands().items():
            
                oprsequence = prodorder.getFinalProduct().getOperationSequences()[prodorder.getID()]

                tardy = "-";lateness = "0"
              

                oprid = 0
                for myopr in oprsequence:
                    myorddata = None
                    
                    mystrt = myopr.getStart()
                    mycomp = myopr.getCompletion()

                    status = ("Finished" if mycomp!= None else ("In Progress" if mystrt!= None else "To Do"))

                    if myopr.isCancelled():
                        status = "Cancelled"

                    status = ("Scheduled" if myopr.getProcessMachine()!= None else status)

                    if status == "Scheduled" and oprid == len(oprsequence)-1:
                        tardy = str(prodorder.getDeadline() < mycomp)
                        lateness = str(max(0,(mycomp-prodorder.getDeadline()).days))

                    
                    if oprid == 0:
                        myorddata = {"ID":prodorder.getID(),"Product":prodorder.getFinalProduct().getName(),"Product/ID":prodorder.getFinalProduct().getID(),"Quantity To Produce":prodorder.getQuantity(),"Deadline":prodorder.getDeadline(),"Reference":prodorder.getReference(),"Work Orders/Work Center":myopr.getName(),"Work Orders/Work Center/ID":myopr.getAlternativeResources()[0].getID(),"Processing Machine":(myopr.getProcessMachine().getName() if myopr.getProcessMachine()!= None else "-"),"Work Orders/Operation":myopr.getReferenceName(),"Operation Order": myopr.getSequenceOrder(),"Work Orders/Expected Duration":myopr.getRandVar().sampleValue(),"Work Orders/Start(ORG)":myopr.getOriginalStart(),"Work Orders/Start":mystrt,"Work Orders/End(ORG)":myopr.getOriginalCompletion(),"Work Orders/End":mycomp,"Work Orders/Status":status,"Tardy":tardy,"Lateness (days)":lateness}
                    else:
                        myorddata = {"ID":prodorder.getID(),"Product":prodorder.getFinalProduct().getName(),"Product/ID":prodorder.getFinalProduct().getID(),"Quantity To Produce":prodorder.getQuantity(),"Deadline":prodorder.getDeadline(),"Reference":prodorder.getReference(),"Work Orders/Work Center":myopr.getName(),"Work Orders/Work Center/ID":(myopr.getAlternativeResources()[0].getID() if len(myopr.getAlternativeResources()) > 0 else "-"),"Processing Machine":(myopr.getProcessMachine().getName() if myopr.getProcessMachine()!= None else "-"),"Work Orders/Operation":myopr.getReferenceName(),"Operation Order": myopr.getSequenceOrder(),"Work Orders/Expected Duration":myopr.getRandVar().sampleValue(),"Work Orders/Start(ORG)":myopr.getOriginalStart(),"Work Orders/Start":mystrt,"Work Orders/End(ORG)":myopr.getOriginalCompletion(),"Work Orders/End":mycomp,"Work Orders/Status":status,"Scheduled":prodorder in self.getSelectedOrders(),"Tardy":tardy,"Lateness (days)":lateness}

                    TBRM_rows.append(myorddata)
                    oprid+=1
                        
            inputdate = ""
            if self.inputdate !=None:
                inputdate = str(self.inputdate.date())

            TBRM_df = pd.DataFrame(TBRM_rows, columns=TBRM_df.columns)
            TBRM_df["Work Orders/Start"] = pd.to_datetime(TBRM_df["Work Orders/Start"]).dt.floor('s')
            TBRM_df["Work Orders/End"] = pd.to_datetime(TBRM_df["Work Orders/End"]).dt.floor('s')


            source_directory = '/content/'
            
            if not self.getSimulator().getController().isOnline(): 
                TBRM_df.to_csv(os.path.join("..", "data", "schedules","TBRM_Plan_"+self.getCurrentInstance().printInstance()+"_"+inputdate+"_"+algorithm+"_"+str((datetime.now()).date())+".csv"),index = False)
                report_df.to_csv(os.path.join("..", "data", "schedules","Report_"+inputdate+"_"+algorithm+"_"+str((datetime.now()).date())+".csv"),index = False)
            else:
                TBRM_df.to_csv(source_directory+'/'+"TBRM_Plan_"+inputdate+"_"+algorithm+"_"+str((datetime.now()).date())+".csv")
                report_df.to_csv(source_directory+'/'+"Report_"+inputdate+"_"+algorithm+"_"+str((datetime.now()).date())+".csv")


        except Exception as e:
            self.getSimulator().saveLog("ERROR: in writing TBRM data "+str(e))
        

        return


##########################################################################################################################################
    def saveResources(self):
        
        
        res_df = pd.DataFrame(columns=["ResourceType","Name","ID","ProcessType","Automated","Alternatives","SetupTime","OperatingEffort","AvailableShifts"])

        for res in self.getResources():
            try: 
                avail_sfhts = ""
                alt_machs = ''
                if res.getAvailableShifts()!= None:
                    for shft in res.getAvailableShifts():
                        avail_sfhts+= ("_" if len(avail_sfhts) > 0 else "")+str(shft)

                    if isinstance(res,Machine):
                        for altmach in res.getAlternatives():
                            alt_machs+=("~" if len(alt_machs) > 0 else "")+str(altmach)
                        
                    resdata = {"ResourceType":res.getType(),"Name":res.getName(),"ID":res.getID(),"ProcessType":res.getProcessType(),"Automated":res.IsAutomated() if isinstance(res,Machine) else None,"Alternatives":alt_machs,"SetupTime":res.getSetupTime() if isinstance(res,Machine) else None,"OperatingEffort":res.getOperatingEffort() if isinstance(res,Machine) else None,"AvailableShifts":avail_sfhts}

                    res_df.loc[len(res_df)] = resdata
            except Exception as e:
                self.getSimulator().saveLog("ERROR: in making resource data "+str(e))    
            

        source_directory = '/content/'
        if not self.getSimulator().getController().isOnline(): 
            res_df.to_csv(os.path.join("..", self.getSimulator().getController().getUseCase(),"Resources_"+str((datetime.now()).date())+".csv"),index = False)
        else:
            res_df.to_csv(source_directory+'/'+"Resources_"+str((datetime.now()).date())+".csv")
            

        return 
########################################################################################################################################
    def ReadSchedules(self):

        try: 
            path = '../data\schedules'
            for root, dirs, files in os.walk(path):
                for name in files:
                    if name.endswith((".csv")): 
                        if name.find("TBRM_Plan_") > -1:
                            self.getSimulator().saveLog("REPORT: "+name)
                            filename = name
                            filename = filename[filename.find("TBRM_Plan_")+len("TBRM_Plan_"):] 
                            datadate = filename[:10] 
                            try: 
                                datadate = datetime.strptime(datadate,"%Y-%m-%d")
                                #self.getSimulator().saveLog("REPORT: datadate "+str(datadate.date()))
                                filename = filename[10:]
                                #self.getSimulator().saveLog("REPORT: rest "+filename)
                                if filename.find("_MILP_") > -1:
                                    filename = filename[filename.find("_MILP_")+len("_MILP_"):] 
                                    constructiontime = filename[:10] 
                                    constructiondate = datetime.strptime(constructiontime,"%Y-%m-%d")
                                    #self.getSimulator().saveLog("REPORT: construction date "+str(constructiondate))
                                    schedule_df =  pd.read_csv(os.path.join("..", "data", "schedules",name))


                                    #self.getSimulator().saveLog("REPORT: data size "+str(len(schedule_df)))

                                    myschedule = Schedule(datadate,constructiondate,"MILP",schedule_df,self)
                                    self.getMySchedules().append(myschedule)
                                if  filename.find("_Simulation_") > -1:
                                    filename = filename[filename.find("_Simulation_")+len("_Simulation_"):] 
                                    constructiontime = filename[:10] 
                                    constructiondate = datetime.strptime(constructiontime,"%Y-%m-%d")
                                    #self.getSimulator().saveLog("REPORT: construction date "+str(constructiondate))
                                    schedule_df =  pd.read_csv(os.path.join("..", "data", "schedules",name))
                                    
                                    #self.getSimulator().saveLog("REPORT: data size "+str(len(schedule_df)))

                                    myschedule = Schedule(datadate,constructiondate,"Simulation",schedule_df,self)
                                    self.getMySchedules().append(myschedule)

                                   
                            except Exception as e:
                                self.getSimulator().saveLog("ERROR: in reading data date of schedule: "+str(e)+", "+name)    
             
                                
                            
        except Exception as e:
                self.getSimulator().saveLog("ERROR: in reading schedules "+str(e))    
        


        return 



