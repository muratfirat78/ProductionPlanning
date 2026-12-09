from simulator import *
from datetime import timedelta,date


#################################################################################
class ProductionAlgManager(AlgorithmManager): 
    def __init__(self,sim,workmgr):
        super().__init__(sim,workmgr) 

        self.decisionalgs = dict() #key: decision type, val: [(algname,algfunction)] 

        self.decisionalgs["Select Items"] = dict() 
        self.decisionalgs["Select Items"]["EDDOrder"] = self.selectItemsEDDOrder
        self.decisionalgs["Select Items"]["CriticalRatio"] = self.selectItemsCriticalRatio
        self.decisionalgs["Select Items"]["UnloadFeasible"] = self.selectItemsFeasibletoUnload

        self.decisionalgs["Assign Equipment"] = dict() 
        self.decisionalgs["Assign Equipment"]["Straight Available"] = self.assignStraightEquipment

        self.decisionalgs["Assign Resource"] = dict() 
        self.decisionalgs["Assign Resource"]["Straight Available"] = self.assignStraightResource
        
        self.decisionalgs["Select Destination"] = dict() 
        self.decisionalgs["Select Destination"]['MostDemanded'] = self.selectDestionationMostDemanded
        self.decisionalgs["Select Destination"]['Checkalternatives'] = self.selectDestinationEarliestAvailable

        self.decisionalgs["Assign Processor"] = dict() 
        self.decisionalgs["Assign Processor"]["Straight Available"] = self.assignStraightProcessor
      

    def getDecisionAlgorithms(self):
        return self.decisionalgs 

    def isSelectableItem(self, item, event):
        # Loading compares waiting orders; other events keep their existing reservations.
        return (item.getReservedEvent() == event or
                (event.getName() == "Trailer Loading" and item.getReservedEvent() is None))

#####################################################################################################################
    def assignStraightEquipment(self,event):

        #self.getSimulator().saveLog("REPORT: >>> Algorithm: assignStraightEquipment function <<<")

        selected_equip = None 
             
        av_equip = [r for r in self.getOperationsManager().getResources() if r.isAvailable() and (r.getType() == event.getEventType().getEquipmentType())]
        comp_equip = [r for r in av_equip if (r.isIdle() and len(r.getItems()) == 0)]
 
                
        if len(comp_equip) > 0:  
            onloc_equip = [r for r in comp_equip if r.getLocation() == event.getFromLocation().getLocation()]
            selected_equip = onloc_equip[0] if len(onloc_equip) > 0 else comp_equip[0] 
        
        return selected_equip
###################################################################################################################################################
    def assignStraightProcessor(self,event):

        #self.getSimulator().saveLog("REPORT: >>> Algorithm: assignStraightProcessor function <<<")
        selected_equip = None

        #if event.getID() == 1098:
        #    self.getSimulator().saveLog("REPORT: event "+event.getName()+"("+str(event.getID())+")- equip: "+event.getEquipment().getName()+", available? "+str(event.getEquipment().isAvailable()))

        
        if event.getEquipment().isAvailable():
            if event.getProcessor()!= None:
                selected_equip = event.getProcessor()
            else: 
                processr = event.getEquipment().getProcessor()
                if processr != None:
                    selected_equip = processr                 
            
        return selected_equip
###################################################################################################################################################
    def assignStraightResource(self,event):
        
        selected_res = None
    
        avail_comp_res = [r for r in self.getOperationsManager().getResources() if r.isAvailable() and r.getType() == event.getEventType().getResourceType()] 
       
        idle_res = [r for r in avail_comp_res if r.isIdle()] 

        if len(idle_res) > 0:
            onloc_res = [r for r in idle_res if r.getLocation() == event.getLocation()]
            selected_res = onloc_res[0] if len(onloc_res) > 0 else idle_res[0]

          
        return selected_res



    def selectDestinationEarliestAvailable(self, event):
 
        self.getSimulator().saveLog(" >>> Algorithm: selectByConsideringAlternativeMachines function <<<")
        self.getSimulator().saveLog(" >>> items in equip: " + str(len(event.getEquipment().getItems())))

        # 1. Collect all items being transported (from equipment or event)
        checkitems = event.getEquipment().getItems()
        if len(checkitems) == 0 and len(event.getItems()) > 0:
            checkitems = event.getItems()

        # 2. Map feasible destination candidates to their item demand count
        select_dict = dict()
        central_inventory = self.getOperationsManager().getCentralInventory()

        for item in checkitems:
            myopr = item.getActiveOperation()
            if myopr is not None:
                # Add all eligible alternative machines for this operation
                #self.getSimulator().saveLog(" >>> REPORT: alternatives "+str([mach.getName() for mach in myopr.getAlternativeResources()]))
                for mach in myopr.getAlternativeResources():
                    select_dict[mach] = select_dict.get(mach, 0) + 1
            else:
                # Items with no remaining operations go to Central Inventory
                select_dict[central_inventory] = select_dict.get(central_inventory, 0) + 1

        if not select_dict:
            return None

        # 3. Select candidate with minimum available time (tie-breaker: maximum item demand)
        def ranking_score(machine):
            
            avail_time = machine.getNextAvailableTime()
            demand = select_dict[machine]
            #self.getSimulator().saveLog(" >>> REPORT:  machine available time "+str(avail_time)+", demand "+str(demand))
            return (avail_time, -demand)

        selected_dest = min(select_dict.keys(), key=ranking_score)

        earliest_avail_time = selected_dest.getNextAvailableTime()

        self.getSimulator().saveLog(
            " >>> event " + event.getName() + "[" + str(event.getID()) + "] returning destination "
            + (selected_dest.getName() if selected_dest is not None else "None")
            + ", available time: " + str(earliest_avail_time)
            + ", dict size " + str(len(select_dict)) + " items " + str(len(checkitems))
        )

        return selected_dest


    def selectDestionationMostDemanded(self,event):
        self.getSimulator().saveLog(" >>> Algorithm: findTrailerDestinationMostDemanded function <<<")
        self.getSimulator().saveLog(" >>> items in equip: "+str(len(event.getEquipment().getItems())))
        select_dict = dict()

        checkitems= event.getEquipment().getItems()

        if len(checkitems) == 0 and len(event.getItems()) >0:
            checkitems = event.getItems()


        for item in checkitems:
            myopr = item.getActiveOperation()
            if myopr!= None: 
                for mach in myopr.getAlternativeResources():
                    if not mach in select_dict:
                        select_dict[mach] = 0
                    select_dict[mach] += 1
            else:
                if not self.getOperationsManager().getCentralInventory() in select_dict:
                    select_dict[self.getOperationsManager().getCentralInventory()] = 0
                select_dict[self.getOperationsManager().getCentralInventory()] += 1

        mostdemanded = None; highestdemand = 0

        for mymach,demand in select_dict.items():
            if mostdemanded == None:
                mostdemanded = mymach
                highestdemand = demand
            else: 
                if highestdemand < demand:
                    mostdemanded = mymach
                    highestdemand = demand
        self.getSimulator().saveLog(" >>> event "+event.getName()+"["+str(event.getID())+"] returning... None? "+str(mostdemanded == None)+", dict size "+str(len(select_dict))+" items "+str(len(event.getEquipment().getItems())))

        
        return mostdemanded
################################################################################################################################################    
    def selectItemsEDDOrder(self,event):
        self.getSimulator().saveLog(" >>> Algorithm: selectItemsEDDOrder <<<")

        select_dict = dict() #determine order items
        orders = []
        event_place = None

        if event.getType() == "Loading":
            event_place = event.getFromLocation()  
        if event.getType() == "Setup":
            event_place = event.getEquipment().getInputBuffer()
        if event.getType() == "Unloading":
            event_place = event.getEquipment()
           
        for item in event_place.getItems():
            if not self.isSelectableItem(item, event):
                continue
            myorder = item.getDemand()
            if not myorder in select_dict:
                select_dict[myorder] = []
                orders.append(myorder)
            select_dict[myorder].append(item)

        if len(orders) == 0:
            self.getSimulator().saveLog(" REPORT: event order list is empty! >>> Algorithm: selectItemsEDDOrder <<<")
            self.getSimulator().saveLog(" REPORT: items: "+str(len(event_place.getItems())))
            self.getSimulator().saveLog(" REPORT: this event "+str(event.getName())+"-"+str(event.getID()))
            
            return None

        
        orders.sort(key=lambda x: x.getDeadline(), reverse= False)      

        select_id = 0
        while len(select_dict[orders[select_id]]) > event_place.getCapacity():
            select_id+=1
            if select_id >= len(orders):
                return None
                
        return  select_dict[orders[select_id]]
################################################################################################################################################### 
    def selectItemsCriticalRatio(self, event):
        """Select an eligible order's items using its critical ratio.

        CR = weekday minutes until the deadline / estimated work left in minutes.
        A lower CR means less time available relative to the work still to do.
        """
        self.getSimulator().saveLog(" >>> Algorithm: selectItemsCriticalRatio <<<")

        # Find where the candidates are waiting. Loading takes items from its
        # source; setup takes them from the machine's input buffer.
        if event.getType() == "Loading":
            event_place = event.getFromLocation()
        elif event.getType() == "Setup":
            event_place = event.getEquipment().getInputBuffer()
        else:
            event_place = event.getEquipment()

        # Never select items already reserved by another event.
        orders = {}
        for item in event_place.getItems():
            if self.isSelectableItem(item, event):
                orders.setdefault(item.getDemand(), []).append(item)

        now = self.getSimulator().getRealTime()
        priorities = []
        for order, items in orders.items():
            # As with EDD, do not split an order's eligible items to make them fit.
            # A different order may still fit, so continue rather than stop.
            if len(items) > event_place.getCapacity():
                continue

            # Estimate work left by adding the recorded durations of open operations.
            # Finished, cancelled and unknown operations do not contribute.
            # The first stored duration avoids drawing a new random sample on every
            # decision. Partial progress in an open operation is not deducted.
            operations = order.getFinalProduct().getOperationSequences()[order.getID()]
            work_left = sum(
                operation.getRandVar().getSampling()[0]
                for operation in operations
                if not operation.isFinished() and not operation.isCancelled()
                and operation.getName() != "Unknown"
            )
            # No operations remain: give these orders priority for handling and
            # avoid division by zero. The first tuple value (0) ranks them first.
            if work_left == 0:
                priorities.append((0, 0, order.getDeadline(), items))
                continue

            deadline = order.getDeadline()
            # Walk from the earlier timestamp to the later one, even if overdue.
            # This lets the same loop count time on both sides of the deadline.
            start, end = sorted((now, deadline))
            minutes = 0
            # Count one day segment at a time: Monday-Friday count for 24 hours;
            # weekends do not count.
            while start < end:
                next_day = (start + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
                day_end = min(next_day, end)
                if start.weekday() < 5:
                    minutes += (day_end - start).total_seconds() / 60
                start = day_end
            # Reverse the sign for a past deadline, so overdue orders generally
            # have a lower CR. An interval containing only weekend time gives zero.
            if deadline < now:
                minutes = -minutes

            # Example: 600 minutes available / 300 minutes of work gives CR = 2.
            # Tuple: (unfinished flag, CR, deadline, items). The deadline breaks
            # ties in CR; items are kept as the result, not used for comparison.
            priorities.append((1, minutes / work_left, deadline, items))

        # No eligible order fits: let the caller handle the unsuccessful decision.
        if not priorities:
            self.getSimulator().saveLog(" REPORT: no eligible order fits the capacity. >>> Algorithm: selectItemsCriticalRatio <<<")
            return None

        # Rank completed orders first, then lowest CR, then earliest deadline.
        return min(priorities, key=lambda priority: priority[:3])[3]

#########################################################################################################################################################

    def selectItemsFeasibletoUnload(self,event):
        self.getSimulator().saveLog(" >>> Algorithm: findTrailerUnloadFeasible function <<<")

        items_to_unload = []
 
        for item in event.getEquipment().getItems():
            myopr = item.getActiveOperation()

            #self.getSimulator().saveLog("REPORT: >>> Next operation none?: "+str(myopr == None))
            if myopr!= None:
                #print(" > "+str(self.getSimulator().getTime())+": >>> item ",item.getID()," opr ",myopr.getName(),  "ev loc ",event.getLocation().getName())
                if event.getToLocation().getMachine() in myopr.getAlternativeResources():
                    items_to_unload.append(item)
            else:
                #print(" > "+str(self.getSimulator().getTime())+": >>> item ",item.getID(),"to no  opr left ", "ev loc ",event.getLocation().getName())
                if event.getToLocation().getLocation() == self.getOperationsManager().getCentralInventory().getLocation():
                    items_to_unload.append(item)
            if len(items_to_unload) == event.getToLocation().getCapacity(): # this getCapacity should return the current available capacity, considering waiting items.  
                break
   
        return items_to_unload

####################################################################################################################################################     
