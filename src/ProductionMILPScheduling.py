from simulator import *
from datetime import timedelta,date
from productionobjects import *
from productionalgs import *
from productiondata import *
import numpy as np
import pandas as pd
from ortools.linear_solver import pywraplp
from timeit import default_timer as timer

class Job(object):
    def __init__(self,myopr,mytype,preempt,myid):
    
        self.Operation = myopr
        self.Scheduled = False
        self.Predecessor = None # to be found after contsruction. 
        self.Successor = None # to be found after contsruction. 
        self.deadline = None
        self.SelectedMatch = None
        self.Start = None
        self.Completion = None
        self.Type = mytype
        self.Preemptable = preempt
        self.Name = mytype+"_"+str(myid)+"_"+str(myopr.getDemand().getFinalProduct().getPN())
        self.ID = myid
        self.MILPConstraint = None # sum(x_jm) <= 1
        self.PrecedenceConstraint = None # sum(x_j'm) <= sum(x_jm) for j -> j'
        self.PrecedenceConstraint2 = None # sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})+M*(1-sum(x_j'm))  for j -> j'
        
     
        self.GCD = None
        self.Matches = []
        self.MatchEdgesDict = dict() # key: machine, val: [edges]
        self.StartVar = None
        self.ScheduledVar = None
        self.ScheduledConstraint = None # A_j <= sum_m(c_mjx_mj)
        self.AdaptedProcessTime = 0 

    def getMatchEdgesDict(self):
        return self.MatchEdgesDict

    def setSelectedMatch(self,mtch):
        self.SelectedMatch = mtch
        return 

    def getSelectedMatch(self):
        return self.SelectedMatch

    def setPredecessorGapVar(self,vr):
        self.PredecessorGapVar = vr
        return 

    def getPredecessorGapVar(self):
        return self.PredecessorGapVar
    
    def setScheduledVar(self,vr):
        self.ScheduledVar = vr
        return 

    def getScheduledVar(self):
        return self.ScheduledVar

    
    def setScheduledConstraint(self,vr):
        self.ScheduledConstraint = vr
        return 

    def getScheduledConstraint(self):
        return self.ScheduledConstraint
    
         
        

    def setGCD(self,gcd):
        self.GCD = gcd
        return 
    def getGCD(self):
        return self.GCD 
        
    def getMyMatches(self):
        return self.Matches

    def getPrecedenceConstraint(self):
        return self.PrecedenceConstraint

    def getPrecedenceConstraint2(self):
        return self.PrecedenceConstraint2
    
    def getPrecedenceConstraint3(self):
        return self.PrecedenceConstraint3

    def setPrecedenceConstraint(self,mycons):
        self.PrecedenceConstraint = mycons
        return 

    def setPrecedenceConstraint2(self,mycons):
        self.PrecedenceConstraint2 = mycons
        return 

    def setPrecedenceConstraint3(self,mycons):
        self.PrecedenceConstraint3 = mycons
        return 

    
    def setPrecedenceConstraint4(self,mycons):
        self.PrecedenceConstraint4 = mycons
        return

    def getPrecedenceConstraint4(self):
        return self.PrecedenceConstraint4 
        

    def getMILPConstraint(self):
        return self.MILPConstraint

    def getProduct(self):
        return self.getOperation().getDemand().getFinalProduct()
        

    def setMILPConstraint(self,mycons):
        self.MILPConstraint = mycons # sum_{j,m}x_jm <= 1


    def isPreemptable(self):
        return self.Preemptable
        
    def getType(self):
        return self.Type
        
    def getID(self):
        return self.ID
        
    def getName(self):
        return self.Name
        
    def setStart(self,myti):
        self.Start = myti
        return 
        
    def getProcessTime(self):
        
        return self.AdaptedProcessTime


    def adaptProcessTime(self):

        pctime =  self.getOperation().getRandVar().sampleValue()  

        self.AdaptedProcessTime = int(pctime/self.getGCD())*self.getGCD()+int(pctime%self.getGCD()>0)*self.getGCD()

        return

    
    def getStart(self):
        return self.Start 

    def setCompletion(self,myti):
        self.Completion = myti
        return 
        
    def getCompletion(self):
        return self.Completion 
         

    def getOperation(self):
        return self.Operation
    def isScheduled(self):
        return self.Scheduled
        
    def setScheduled(self):
        self.getOperation().setStatus("Scheduled")
        self.Scheduled = True
        return

############################################################################################
    def getEarliestStart(self,schjoblist):

        mypredecessor = self.getPredecessor(); lst = 0

        while mypredecessor!= None: 
            if mypredecessor.isScheduled():
                lst =  max(lst,mypredecessor.getCompletion())
                break #no paraellel precdence relations
            else: 
                if mypredecessor.getOperation().isFinished() or mypredecessor.getOperation().isCancelled():
                    mypredecessor = mypredecessor.getPredecessor()
                else:
                    if mypredecessor in schjoblist:
                        break
                        
        return lst
###########################################################################################                    

    def setPredecessor(self,mypr):
        self.Predecessor= mypr
        return
        
    def getPredecessor(self):
        return self.Predecessor

    def setSuccessor(self,mypr):
        self.Successor= mypr
        return
        
    def getSuccessor(self):
        return self.Successor

#########################################################################
    def getSuccessortoSchedule(self):

        mysuccessor = self.getSuccessor()

        while mysuccessor!= None: 
            if mysuccessor.getOperation().isCancelled() or mysuccessor.getOperation().isFinished():
                mysuccessor = mysuccessor.getSuccessor()
            else:
                return mysuccessor


        return mysuccessor
#########################################################################

#########################################################################
    def getPredecessortoSchedule(self):

        mypredecessor = self.getPredecessor()

        while mypredecessor!= None: 
            if mypredecessor.getOperation().isCancelled() or mypredecessor.getOperation().isFinished():
                mypredecessor = mypredecessor.getPredecessor()
            else:
                return mypredecessor


        return mypredecessor
#########################################################################

    def setDeadLine(self,dd):
        self.deadline = dd
        return 
    def getDeadLine(self):
        return self.deadline 

    def isSchedulable(self):

        if self.isScheduled() or self.getOperation().isCancelled() or self.getOperation().isFinished():
            return False
        else:
            if self.getPredecessor() != None:
                return self.recursiveSchedulableCheck(self.getPredecessor())

        return True


    def recursiveSchedulableCheck(self,pred):

        if pred.isScheduled() or pred.getOperation().isCancelled() or pred.getOperation().isFinished():
            if pred.getPredecessor() == None:
                return True
            else:
                return self.recursiveSchedulableCheck(pred.getPredecessor())
        else:
            return False


        

##############################################################################
class SchOperator(object):
    def __init__(self,myoprtr):

        self.Operator = myoprtr
        self.Matches = dict() # key: job, value: (start,comp)
        self.Schedule = dict() # key: job, value: (start,comp)
        self.Shiftjobs = dict() # key: shift, value: [job] #setup jobs in the shift

    def getOperator(self):
        return self.Operator

    def getSchedule(self):
        return self.Schedule

    def getShiftjobs(self):
        return self.Shiftjobs
##################################################################################################
class MatchVar(object):
    def __init__(self,mach,job,start,stshift,comp):
        self.Machine = mach
        self.Job = job
        self.Start = start
        self.Completion = comp
        self.MILPVar = None
        self.StartShift = stshift
        self.ShiftUse = dict()  #key: shift, val: used man-hour capacity


    def getShiftUse(self):
        return self.ShiftUse

    def getStartShift(self):
        return self.StartShift

    def setMILPVar(self,myvar):
        self.MILPVar = myvar
        return

    def getMILPVar(self):
        return self.MILPVar

    def getMachine(self):
        return self.Machine 

    def getJob(self):
        return self.Job

    def getStart(self):
        return self.Start

    def getCompletion(self):
        return self.Completion 

    def printMatch(self):
        return " Match: "+self.getJob().getOperation().getName()+", mach  "+self.getMachine().getMachine().getName()+" start "+str(self.getStart())+" comp "+str(self.getCompletion())
        
################################################################################
class SchMachine(object):
    def __init__(self,mymach):

        self.Machine = mymach
        self.Matches = [] # key: slot, value: [match]
        self.Schedule = [] # ((startshift,starttime),(completeshift,completetime))
        self.JobStarts = [] # [(job,starttime)]
     
        self.Shiftjobs = dict() # key: shift, value: [job] , jobs that start in the shift
        self.MILPConstraints = [] # x_jm + x_j'm <= 1
        self.MyShifts = [] 
        self.Schedule_df = pd.DataFrame(columns=["PN","Quantity","Work Orders/Start","Work Orders/End","Work Orders/Work Center","Work Orders/Expected Duration","Product/ID","Quantity","Product","Deadline","Reference"])

        self.makespanVar = None
        self.makespanCons = None
        self.MatchingEdgesDict = dict() # key: shift, val: SlotEdgesDict  (key:(st,end), val: [EdgeVar]) 


    def getMatchingEdgesDict(self):
        return self.MatchingEdgesDict

    def setMakeSpanCons(self,mycons):
        self.makespanCons = mycons
        return

    def getMakeSpanCons(self):
        return self.makespanCons

    def setMakeSpanVar(self,myvr):
        self.makespanVar = myvr
        return

    def getMakeSpanVar(self):
        return self.makespanVar

    def getMyShifts(self):
        return self.MyShifts

    def calculateUtilization(self):

        activetime = 0

        for schid in range(len(self.getJobStarts())):
            starttuple = self.getJobStarts()[schid]
            activetime+= starttuple[0].getOperation().getRandVar().sampleValue()


        totaltime = 0

        for shift in self.getMyShifts():
            totaltime+= shift.getEndTime() - shift.getStartTime()


        if totaltime > 0:
            return 100*(activetime/totaltime)
        else: 
            return 0

    def getJobStarts(self):
        return self.JobStarts
 

    def getScheduleDF(self):
        return self.Schedule_df

    def getSchedule(self):
        return self.Schedule

    def getMachine(self):
        return self.Machine
    def getMatches(self):
        return self.Matches

   

###############################################################################    
    def getTimeLength(self,start,end):
        timelength = 0

        for shift in self.getMyShifts():
            if start > shift.getEndTime():
                continue
            if end < shift.getStartTime() :
                break
      
            timelength+=  min(shift.getEndTime(),end)-max(shift.getStartTime(),start)

           
     
        return timelength


################################################################################
class Shift(object):
    def __init__(self,mydate,shiftno,start,shiftmins):
        self.Date = mydate
        self.ShiftNo = shiftno
        self.Next = None
        self.Starttime = start
        self.Endtime = start+shiftmins

        self.MFCapconstraint = None
        self.BWCapconstraint = None
        self.FTEUse = dict() # key: process type, val: available man-hour in the shift. 

    def getFTEUse(self):
        return self.FTEUse

    def setMFCapconstraint(self,mycon):
        self.MFCapconstraint = mycon
        return

    def setBWCapconstraint(self,mycon):
        self.BWCapconstraint = mycon
        return

    def getMFCapconstraint(self):
        return self.MFCapconstraint 

    def getBWCapconstraint(self):
        return self.BWCapconstraint 

    def setNext(self,mysh):
        self.Next = mysh
        return 
    def getStartTime(self):
        return self.Starttime

    def getNext(self):
        return self.Next
        
         
    def getDay(self):
        return self.Date

    def getShiftNo(self):
        return self.ShiftNo

    def getEndTime(self):
        return self.Endtime

    def printShift(self,milpmgr):
        return str(self.getDay())+", no "+str(self.getShiftNo())+", times: "+str(self.getStartTime())+"-"+str(self.getEndTime())+", MF opr_cap: "+str(self.getOperatorCapacity("Metal forming",milpmgr))+", BW opr_cap: "+str(self.getOperatorCapacity("Benchwork",milpmgr))

    def getOperatorCapacity(self,processtype,milpmgr):

        operator_capacity = 0
        for oprtr in milpmgr.getOperators():
            if oprtr.getProcessType() == processtype:
                if self.getShiftNo() in oprtr.getAvailableShifts():
                    operator_capacity+=milpmgr.getShiftMinutes()

                    
        return operator_capacity
        
#############################################################################

#################################################################################
class ProductionMILPManager(MILPManager): 
    def __init__(self,sim):
        super().__init__(sim)

        self.Jobs = []
        self.Machines = [] 
        self.SchedulableJobs = []
        self.Operators = []
        self.Shifts = dict() # key: day, val: dict()  key: no, value: shift
        self.TimeHorizon = None   
        self.shift_minutes = 479
        self.shiftmapping = {0:3,1:3,2:3,3:3,4:3,5:3,6:3,7:3,8:1,9:1,10:1,11:1,12:1,13:1,14:1,15:1,16:2,17:2,18:2,19:2,20:2,21:2,22:2,23:2}
        self.CurrentJobID = 0
        self.matchesperslot = 3
        self.matchincrement = 30
        self.timelimitsecs = 600
        self.optimalitygap = 0.05
        self.machinedict = dict()
        self.MILPModel = None
        self.writeMILP = False
        self.deadlinemax = None
        self.deadlinemin = None
        self.maxprocesstime = None
        self.minprocesstime = None
        self.RunEdges = 0

        self.solverType = "SCIP"
        self.MILPRound = 1
        self.bigM = 100000000
        self.epsilon = 0.001
        self.OperationJobDict = dict()
        self.direct_jobs = 20; self.first_successors = 15; self.second_successors = 15; self.third_successors = 15; 
        self.MatchingTimeGranularity = 15
        self.periodvarlimit = 50
        self.jobvarlimit = 75


    def increaseRunEdges(self):
        self.RunEdges+=1
        return
    def resetRunEdges(self):
        self.RunEdge = 0
        return

    def getRunEdges(self):
        return self.RunEdges 

    def getJobVarLimit(self):
        return self.jobvarlimit 
    def getperiodvarlimit(self):
        return self.periodvarlimit 

    def setMatchingTimeGranularity(self,tg):
        self.MatchingTimeGranularity = tg
        return

    def getMatchingTimeGranularity(self):
        return self.MatchingTimeGranularity
        

    def setMaxProcessTime(self,pt):
        self.maxprocesstime = pt
        return 
    def getMaxProcessTime(self):
        return self.maxprocesstime
    def setMinProcessTime(self,pt):
        self.minprocesstime = pt
        return 
    def getMinProcessTime(self):
        return self.minprocesstime

    def getOperationJobDict(self):
        return self.OperationJobDict


    def setMaxDeadLine(self,dd):
        self.deadlinemax = dd
        return
    def setMinDeadLine(self,dd):
        self.deadlinemin = dd
        return

    def getMaxDeadLine(self):
        return self.deadlinemax 

    def getMinDeadLine(self):
        return self.deadlinemin
    
    def getMachineDict(self):
        return self.machinedict

    def getShiftMinutes(self):
        return self.shift_minutes

    def getMatchespershift(self):
        return self.matchespershift
        
    def getShifts(self):
        return self.Shifts

    def giveJobID(self):
        self.CurrentJobID+=1 
        return self.CurrentJobID

    def getJobs(self):
        return self.Jobs
    def getMachines(self):
        return self.Machines
    def getOperators(self):
        return self.Operators
    
    def convertSimTime(self,mydate):

        mindeadline = self.getMinDeadLine()
        new_date = mindeadline.replace(hour = 0,minute=0, second=0, microsecond=0)
        
        return 28800+mydate.hour*60+mydate.minute+1440*(mydate - new_date).days

    def convertSimTimeToLSTDate(self,mytime):
        mindeadline = self.getMinDeadLine()
        new_date = mindeadline.replace(hour = 0,minute=0, second=0, microsecond=0)

        return new_date+timedelta(minutes = mytime-28800)
        
    def convertSimTimeToDate(self,mytime):    
        return self.getSimulator().getStartDay()+timedelta(minutes = mytime)
 
##############################################################################################################
    def giveLST(self,job,comptime):

        progress = self.getProgress()

        currenttime = comptime
        processtime =  job.getProcessTime()

        if len(job.getOperation().getAlternativeResources()) == 0:
            return 50000
  
        jobmach =  job.getOperation().getAlternativeResources()[0]

        while processtime > 0:
            if self.getShiftNo(currenttime) in jobmach.getAvailableShifts():
                
                currshiftstart = self.getShiftStart(currenttime)           
                if currenttime - processtime >= currshiftstart:
                    currenttime= currenttime - processtime
                    processtime = 0
                else:
                    processtime-= (currenttime-currshiftstart)
                    currenttime= currshiftstart - 1
            else: 
                currenttime= currenttime - (self.shift_minutes+1)


        return currenttime
##########################################################################################################
    def checkRescheduleTolerance(self,job):

        progress = self.getProgress()

        proctime = job.getProcessTime()

        latest_completion = job.getCompletion()

        #progress.value+=" Job "+str(job.getName())+" > latest_completion "+str(latest_completion)+"\n"

        completion_date = self.convertSimTimeToDate(job.getCompletion())

        #progress.value+=" Job "+str(job.getName())+" > completion_date "+str(completion_date)+", deadline: "+str(job.getDeadLine())+"\n"

       
            
        
        if job.getDeadLine() > completion_date:
            latest_completion = (job.getDeadLine() - self.getSimulator().getStartDay()).total_seconds()/60

        if job.getSuccessor() != None: 
            if job.getSuccessor().isScheduled():
                latest_completion = min(latest_completion,job.getSuccessor().getStart())



        #progress.value+=" > latest_completion "+str(latest_completion)+"\n"
        
        
        earliest_start = job.getStart()

      
        #progress.value+=" > latest_completion "+str(latest_completion)+"\n"


        if job.getPredecessor()!= None: 
            if job.getPredecessor().isScheduled():
                earliest_start = min(job.getStart(),job.getPredecessor().getCompletion())
        else:
            earliest_start = 0
      

     

       
        progress.value+=" >  st "+str(job.getStart())+", es "+str(earliest_start)+", p: "+str(proctime)+", lc: "+str(latest_completion)+", c "+str(job.getCompletion())+", d: "+str((job.getDeadLine() - self.getSimulator().getStartDay()).total_seconds()/60)+", tol: "+str((latest_completion-earliest_start)/(job.getCompletion()-job.getStart()))+"\n"

        return (latest_completion-earliest_start)/(job.getCompletion()-job.getStart())
 
##############################################################################################################
    def checkFeasibility(self,machine,slotlength,slotshifts,shift,starttime,job):

        Reason = ""
        completion = None
        progress = self.getProgress()
        shiftfteuse = dict()


        #progress.value+=" > feasibility check 1.."+str(job.getEarliestStart())+"\n"

        

        if starttime < job.getEarliestStart(self.getSchedulableJobs()):
            return (False,completion,shiftfteuse)

        #progress.value+=" > feasibility check 2.."+"\n"

        if job.getProcessTime() > slotlength:
            Reason+=" Slot has shorter length than job proceess time"
            return (False,completion,shiftfteuse)


        #progress.value+=" > feasibility check 3.."+"\n"

        if machine.getMachine().getName() != "OUT - Outsourced activity_(OUT - Outsourced)":
            # check start conflicting jobs      
            for jobsch in machine.getSchedule():
                if jobsch[0][1] <= starttime and jobsch[1][1] >= starttime:
                    return (False,completion,shiftfteuse) 


        #progress.value+=" > feasibility check finding completion time .."+"\n"
        
        # tracking the start till the completion 
        currenttime = starttime
        procss_shft_strt = currenttime
        proctime = job.getProcessTime()

        shiftid = 0
        
        for slotshift in slotshifts:
            if slotshift == shift:
                break
            shiftid+=1

        currentshift = slotshifts[shiftid]
        procss_shft_strt = starttime

        
        while proctime > 0: 
            if proctime <= currentshift.getEndTime() - procss_shft_strt: 
                currenttime = proctime+procss_shft_strt
                shiftfteuse[currentshift] = proctime
                proctime = 0       
            else: 
                shiftfteuse[currentshift] = (currentshift.getEndTime()+1 - procss_shft_strt)
                shiftid+=1
                if shiftid >= len(slotshifts):
                    return (False,completion) 
                proctime -= (currentshift.getEndTime()+1 - procss_shft_strt)
                currentshift = slotshifts[shiftid]
                procss_shft_strt = currentshift.getStartTime()
                currenttime = procss_shft_strt

        if machine.getMachine().getName() != "OUT - Outsourced activity_(OUT - Outsourced)":
        # check completion conflicting jobs
            for jobsch in machine.getSchedule():
                if jobsch[0][1] <= currenttime and jobsch[1][1] >= currenttime:
                    return (False,completion,shiftfteuse) 

        if machine.getMachine().getName() != "OUT - Outsourced activity_(OUT - Outsourced)":
        # now only jobs that are processed between start and completions times are left. 
            for jobsch in machine.getSchedule():
                if jobsch[0][1] >= starttime and jobsch[1][1] <= currenttime:
                    return (False,completion,shiftfteuse) 

        completion = currenttime

        return (True,completion,shiftfteuse)     

#############################################################################################################################
 
####################################################################################################################################

    def getShift(self,mytime):

        mydate = self.convertSimTimeToDate(mytime)
        shftno = self.getShiftNo(mytime)

        return self.getShifts()[mydate][shftno]
        


    def getShiftStart(self,mytime):
        return  (mytime//(self.shift_minutes+1))*(self.shift_minutes+1)

    def getShiftEnd(self,mytime):
        return self.getShiftStart(mytime)+self.shift_minutes*int((mytime%self.shift_minutes)>0)

    def getShiftNo(self,mytime):
        
        return self.shiftmapping[self.convertSimTimeToDate(mytime).hour]


    def setTimeHorizon(self,th):
        self.TimeHorizon = th
        return
        
    def getTimeHorizon(self):
        return self.TimeHorizon 
########################################################################################################################
#########################################################################################################################
    def constructInstance(self):

        progress = self.getProgress()

        progress.value+=" Scheduling problem instance construction \n" 

        passeddeadlines = 0
        self.setMatchingTimeGranularity(10)

        progress.value+=" > Time slot length in minutes: "+str(self.getMatchingTimeGranularity())+"\n"
       
        self.setTimeHorizon(self.getSimulator().getTimeLimit())

        deadline_max = max([p.getDeadline() for p in self.getSimulator().getController().getWorkManager().getSelectedOrders()])
        deadline_min = min([p.getDeadline() for p in self.getSimulator().getController().getWorkManager().getSelectedOrders()])

        self.setMaxDeadLine(deadline_max)
        self.setMinDeadLine(deadline_min)

        try: 
            # iterate production orders to construct jobs. 
            jobstoschedule = 0
            for prodorder in self.getSimulator().getController().getWorkManager().getSelectedOrders():
    
                operation_sequence = prodorder.getFinalProduct().getOperationSequences()[prodorder.getID()]
    
                previous_job = None
                oprid = 1
                for operation in operation_sequence:
                    myjob = Job(operation,"Processing",True,self.giveJobID()) # args: myopr,mytype,preempt,myid

                    myjob.setGCD(self.getMatchingTimeGranularity())
                    myjob.adaptProcessTime()

                    
                    self.getOperationJobDict()[operation] = myjob

                    if not (operation.isCancelled() or operation.isFinished()):
                        
                        if self.getMaxProcessTime() == None:
                            self.setMaxProcessTime(myjob.getProcessTime())
                        else:
                            if self.getMaxProcessTime() < myjob.getProcessTime():
                                self.setMaxProcessTime(myjob.getProcessTime())

                        if self.getMinProcessTime() == None:
                            self.setMinProcessTime(myjob.getProcessTime())
                        else:
                            if self.getMinProcessTime() > myjob.getProcessTime():
                                self.setMinProcessTime(myjob.getProcessTime())

                            
                                
                        jobstoschedule+=1
                        
                   
                    self.getJobs().append(myjob);
  
                    if previous_job!= None:
                        previous_job.setSuccessor(myjob)
                        myjob.setPredecessor(previous_job)

                    
                    
                    if oprid == len(operation_sequence): # last job

                        if prodorder.getDeadline() < self.getSimulator().getStartDay():
                            #progress.value+=" PASSED deadline*** "+str(prodorder.getDeadline())+"< "+str( self.getSimulator().getStartDay())+" \n" 
                            passeddeadlines+=1
                            

                        myjob.setDeadLine(prodorder.getDeadline())

                        curr_deadline = self.convertSimTime(myjob.getDeadLine())#prodorder.getDeadline())
                        successorlst = self.giveLST(myjob,curr_deadline)
                        predjob = myjob.getPredecessor()
                        preddepth = 1
                        while predjob!= None:
                            
                            predjob.setDeadLine(self.convertSimTimeToLSTDate(successorlst))
                            successorlst = self.giveLST(predjob,successorlst)
                            predjob = predjob.getPredecessor()
                            preddepth+=1
      
                    oprid+=1
                    previous_job = myjob

            # iterate resources to construct Machines and get operators
            for resource in self.getSimulator().getController().getWorkManager().getResources():
                if isinstance(resource,Machine):
                    mymachine = SchMachine(resource)
                    self.getMachines().append(mymachine)  
                    self.getMachineDict()[resource] = mymachine
                if isinstance(resource,Operator):
                    self.getOperators().append(resource)

            if self.getMaxProcessTime() == self.getMinProcessTime():
                self.setMaxProcessTime(self.getMaxProcessTime()+1)
     
            progress.value+=" > Selected orders: "+str(len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))+"\n"
            progress.value+=" > Time horizon: "+str(self.getTimeHorizon())+"\n"
            progress.value+=" > No Jobs: "+str(len(self.getJobs()))+", to be scheduled: "+str(jobstoschedule)+ "\n" 
            progress.value+=" > No Machines: "+str(len(self.getMachines()))+", No Operators: "+str(len(self.getOperators()))+"\n"
            progress.value+=" > PASSED deadlines  "+str(passeddeadlines)+" \n" 
                            

          

            
         
            # time count: 

            #progress.value+=" > Shift creation starts.. "+ "\n" 
            mytime = 0
            prev_shift = None
            myshift = None
        
            while mytime < self.getTimeHorizon():
                mydate = self.convertSimTimeToDate(mytime)
                shftno = self.shiftmapping[mydate.hour]
              
        
                while mydate.weekday() >= 5:
                    mytime+=self.shift_minutes+1
                    mydate = self.convertSimTimeToDate(mytime)
                    shftno = self.shiftmapping[mydate.hour]

                
                myshift = Shift(mydate.date(),shftno,mytime,self.shift_minutes)
                if not mydate.date() in self.getShifts():
                    self.getShifts()[mydate.date()] = dict()
                
                #progress.value+=" >> date: "+str(mydate.date())+", shift no "+str(shftno)+"\n"
                
               
                self.getShifts()[mydate.date()][shftno] = myshift

                if prev_shift!= None:
                    prev_shift.setNext(myshift)

                prev_shift = myshift

                mytime+=self.shift_minutes+1

            
            #progress.value+=" > Shift creation completed.. "+ "\n" 

            
            for mach in self.getMachines():  
                mytime = 0 
                mydate = self.convertSimTimeToDate(mytime)
                shftno = self.shiftmapping[mydate.hour]
        
                while mydate.weekday() >= 5:
                    mytime+=self.shift_minutes+1
                    mydate = self.convertSimTimeToDate(mytime)
                    shftno = self.shiftmapping[mydate.hour]

                #progress.value+=" first date.."+str(mydate)+"\n"

                if mydate.date() in self.getShifts():
                    #progress.value+=" shifts on first date .."+str([k for k in self.getShifts()[mydate.date()].keys()])+"\n"
                    currentshift = self.getShifts()[mydate.date()][3] # very first shift
                else:
                    progress.value+="ERROR: first date not in shifts.."+"\n"

                #progress.value+="first shift none? "+str(currentshift== None)+"\n"
                while currentshift!= None:
                    if currentshift.getShiftNo() in mach.getMachine().getAvailableShifts():
                        if mach.getMachine().IsAutomated():
                            if currentshift.getShiftNo() != 3 or len(mach.getMyShifts()) > 0:
                                mach.getMyShifts().append(currentshift)
                                mach.getMatchingEdgesDict()[currentshift] = dict() # SlotEdgesDict key: (st,end), val: [Edgevar]
                                slotstart = currentshift.getStartTime()

                                processmachine = mach.getMachine()

                                #progress.value+=" >> Mach "+processmachine.getName()+", Shift: "+currentshift.printShift(self)+"\n"
                                #progress.value+=" >> Shift start slot: "+str(slotstart)+", granularity: "+str(self.getMatchingTimeGranularity())+"\n"

                                while slotstart < currentshift.getEndTime():
                                    mach.getMatchingEdgesDict()[currentshift][(slotstart,slotstart+self.getMatchingTimeGranularity())] = []
                                    #progress.value+=" >>    Time slot ("+str(slotstart)+","+str(slotstart+self.getMatchingTimeGranularity())+")"+"\n"
                                    slotstart+=self.getMatchingTimeGranularity()
                        else:
                            
                            mach.getMyShifts().append(currentshift)
                            mach.getMatchingEdgesDict()[currentshift] = dict() # SlotJobsDict key: (st,end), val: [Jobs]
                            slotstart = currentshift.getStartTime()

                            processmachine = mach.getMachine()

                            #progress.value+=" >> Mach "+processmachine.getName()+", Shift: "+currentshift.printShift(self)+"\n"
                            #progress.value+=" >> Shift start slot: "+str(slotstart)+", granularity: "+str(self.getMatchingTimeGranularity())+"\n"

                           
                            while slotstart < currentshift.getEndTime():
                                mach.getMatchingEdgesDict()[currentshift][(slotstart,slotstart+self.getMatchingTimeGranularity())] = []
                                #progress.value+=" >>    Time slot ("+str(slotstart)+","+str(slotstart+self.getMatchingTimeGranularity())+")"+"\n"
                                slotstart+=self.getMatchingTimeGranularity()
                            
                    currentshift = currentshift.getNext()


                if mach.getMachine().getName() == "UMC400_(M5-06)":
                    progress.value+=" mach "+mach.getMachine().getName()+" no.shifts: "+str(len(mach.getMyShifts()))+"\n"
                

            

        except Exception as e:
            progress.value+="ERROR: MILP instance construction "+str(e)+"\n"
            
        return
######################################################################################################################

#########################################################################################################################
    def constructSchedule(self):

        progress = self.getProgress()

        reportdict = dict()
        
        self.constructInstance()


        for date,noshiftdict in self.getShifts().items():
            for shiftno,myshift in noshiftdict.items():
                myshift.getFTEUse()["Metal forming"] = 0
                myshift.getFTEUse()["Benchwork"] = 0

        totalscheduled = 0
        nrscheduled = 1

        ########## MAIN SCHEDULING LOOP: MILP RUNS ############################
        # Stopping criteria: 1- No match found, 2- No job scheduled      
        while nrscheduled > 0: 
            
            self.MILPModel = pywraplp.Solver.CreateSolver(self.solverType)
            if not self.MILPModel:
                progress.value+=" > ERROR: Model could not be created.."+"\n"
            objective = self.MILPModel.Objective(); objective.SetMaximization()

            try: 
                for date,noshiftdict in self.getShifts().items():
                    for shiftno,myshift in noshiftdict.items():
                        capcons = self.MILPModel.Constraint(0,myshift.getOperatorCapacity("Metal forming",self),str(myshift.getDay())+"_"+str(shiftno)+"_MFcap")
                        myshift.setMFCapconstraint(capcons)
                        capcons2 = self.MILPModel.Constraint(0,myshift.getOperatorCapacity("Benchwork",self),str(myshift.getDay())+"_"+str(shiftno)+"_BWcap")
                        myshift.setBWCapconstraint(capcons2)
            except Exception as e:
                progress.value+="ERROR: in shift constraints "+str(e)+"\n"

            self.selectJobs(self.MILPRound)
            self.findMatchingEdges()
            
            if self.getRunEdges() == 0: 
                break 

            '''
            for mach in self.getMachines():  
                if mach.getMachine().getName() == "M3-02_(FR3_02)":
                    progress.value+=" > Mach "+mach.getMachine().getName()+"\n"
                    for myshift,edgedict in mach.getMatchingEdgesDict().items():
                        if sum([len(edgevarlist) for timeperiod,edgevarlist in edgedict.items()]) > 0:
                            progress.value+=" >>   Shift: "+myshift.printShift(self)+"\n"
                            progress.value+=" >>>    Edges"+str([str(timeperiod)+":"+str(len(edgevarlist)) for timeperiod,edgevarlist in edgedict.items() if len(edgevarlist) > 0])+"\n" 
                        #progress.value+=" >>>    Set*Edges"+str([str(timeperiod)+":"+str(len(set(edgevarlist))) for timeperiod,edgevarlist in edgedict.items() ])+"\n" 
            '''
            
            self.checkConflicts()
            progress.value+="Round "+str(self.MILPRound)+" starts solving... \n" 
      
            nrscheduled = self.solveProblem()
            totalscheduled+=nrscheduled 
            self.MILPRound+=1
        ########## MAIN SCHEDULING LOOP: MILP RUNS ############################


        progress.value+=" total scheduled jobs: "+str(totalscheduled)+", all to schedule: "+str(len([j for j in self.getJobs() if not (j.getOperation().isCancelled() or j.getOperation().isFinished())]))+"\n"

        tardyorders = 0; completedorders = 0; totallateness = 0
         # check precedence feasibility:  
        progress.value+=" checking precedence feasibilities.. "+"\n"
        for prodorder in self.getSimulator().getController().getWorkManager().getSelectedOrders():
            operation_sequence = prodorder.getFinalProduct().getOperationSequences()[prodorder.getID()]

            active_predecessor = None
            
            for oprind in range(len(operation_sequence)):
                operation = operation_sequence[oprind]
                if operation.isCancelled():
                    continue

                if operation.isFinished():
                    active_predecessor = operation
                    continue
                    
                if  not self.getOperationJobDict()[operation].isScheduled():
                    break

                
                if active_predecessor != None:
                    if active_predecessor.getCompletion() > operation.getStart():
                        progress.value+="Precedence violation: operation "+str(operation.getName())+" starts "+str(operation.getStart())+" before pred "+str(active_predecessor.getName())+" gets completed"+str(active_predecessor.getCompletion())+"\n"
                        
                active_predecessor = operation
    
       

        try: 
            progress.value+="finding machine utilizations and schedules "+"\n"

            schedule_end_date = self.convertSimTimeToDate(self.getTimeHorizon())

            inputdate = ""
            if self.getSimulator().getController().getWorkManager().getInputDate() !=None:
                inputdate = str(self.getSimulator().getController().getWorkManager().getInputDate().date())

            allschedule_df = pd.DataFrame()
            for resource in self.getSimulator().getController().getWorkManager().getResources():
                if resource in self.getMachineDict():

                    machine = self.getMachineDict()[resource]
                    progress.value+= "Utilization of machine "+resource.getName()+": "+str(round(machine.calculateUtilization(),2))+"\n"   
                    reportdict["Utilization_"+str(len(reportdict))] = (" Machine "+resource.getName(),str(round(machine.calculateUtilization(),2))+" %")
                    for schid in range(len(machine.getJobStarts())):
                        schtuple = machine.getSchedule()[schid]; starttuple = machine.getJobStarts()[schid]
    
                        schedule_row = {"PN":starttuple[0].getProduct().getPN(),"Quantity":starttuple[0].getOperation().getDemand().getQuantity(),"Work Orders/Start":self.convertSimTimeToDate(schtuple[0][1]),"Work Orders/End":self.convertSimTimeToDate(schtuple[1][1]),"Work Orders/Work Center":machine.getMachine().getName(),"Work Orders/Expected Duration":starttuple[0].getOperation().getRandVar().sampleValue(),"Product/ID":starttuple[0].getOperation().getDemand().getFinalProduct().getID() ,"Quantity":starttuple[0].getOperation().getDemand().getQuantity(),"Product":starttuple[0].getOperation().getDemand().getFinalProduct().getName(),"Deadline":starttuple[0].getOperation().getDemand().getDeadline(),"Reference":starttuple[0].getOperation().getDemand().getReference()}
                        machine.getScheduleDF().loc[len(machine.getScheduleDF())] = schedule_row

                    

            source_directory = '/content/'
            progress.value+= "schedules of machines... "+"\n"  
            for resource in self.getSimulator().getController().getWorkManager().getResources():
                if resource in self.getMachineDict():
                    machine = self.getMachineDict()[resource]

                    machine.getScheduleDF()["Work Orders/Start"] = pd.to_datetime(machine.getScheduleDF()["Work Orders/Start"]).dt.floor('s')
                    machine.getScheduleDF()["Work Orders/End"] = pd.to_datetime(machine.getScheduleDF()["Work Orders/End"]).dt.floor('s')

                    allschedule_df = pd.concat([allschedule_df,machine.getScheduleDF()], ignore_index=True)

                
            if not self.getSimulator().getController().isOnline():
                allschedule_df.to_csv(os.path.join("..", "data", "schedules"+"Machines_"+inputdate+"_MILP_"+str((datetime.now()).date())+".csv"),index = False)
            else:
                allschedule_df.to_csv(source_directory+'/'+"Machines_"+inputdate+"_MILP_"+str((datetime.now()).date())+".csv",index = False)

                        

            # find and write the lateness, tardiness, and earliness. 
            maxlateness = 0
            minlateness = 1000000
            for order in self.getSimulator().getController().getWorkManager().getSelectedOrders():
                opr_seq = order.getFinalProduct().getOperationSequences()[order.getID()]
                completedate = None
                incomplete_processtime = 0
                for myopr in opr_seq:
                    if myopr.isCancelled() or myopr.isFinished():
                        continue
                    if myopr in self.getOperationJobDict():
                        myjob = self.getOperationJobDict()[myopr]
                        if myjob.isScheduled():
                            if completedate == None: 
                                completedate = myjob.getCompletion()
                            else:
                                if completedate < myjob.getCompletion():
                                    completedate = myjob.getCompletion()
                        else:
                            incomplete_processtime+=myjob.getProcessTime()
                            completedate = None
                            break

                if completedate== None:
                    order.setMILPCompletion(schedule_end_date+timedelta(minutes=incomplete_processtime))
                else:
                    order.setMILPCompletion(self.convertSimTimeToDate(completedate))
                    completedorders+=1

                    
                if order.getDeadline() < order.getMILPCompletion():
                    reportdict["Tardiness_"+str(len(reportdict))] = (" Order "+str(order.getID())," Tardy" )
                    reportdict["Lateness_"+str(len(reportdict))] =(" Order "+str(order.getID()),str((order.getMILPCompletion() - order.getDeadline()).days)+" days")
                    tardyorders+=1
                    maxlateness = max((order.getMILPCompletion() - order.getDeadline()).days,maxlateness)
                    minlateness = min((order.getMILPCompletion() - order.getDeadline()).days,minlateness)
                    totallateness+= (order.getMILPCompletion() - order.getDeadline()).days 
                    
                

            reportdict["Size_"+str(len(reportdict))] = ("All Orders",len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))
            reportdict["Tardiness_"+str(len(reportdict))] = ("All Orders",tardyorders)
            if len(self.getSimulator().getController().getWorkManager().getSelectedOrders())>0:
                reportdict["Lateness_"+str(len(reportdict))] =("Overall Average",totallateness/len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))

            reportdict["Lateness_"+str(len(reportdict))] = ("Overall minium",minlateness)
            reportdict["Lateness_"+str(len(reportdict))] = ("Overall maximum",maxlateness)
           
        except Exception as e:
            progress.value+="ERROR: in writing machine schedules "+str(e)+"\n"     

        try: 
            progress.value+=">>> MILP parameters -> schedulable jobs: "+str(self.direct_jobs)+", first_successors: "+str(self.first_successors)+", second_successors: "+str(self.second_successors)+"\n"
            progress.value+=">>> Completed orders: "+str(completedorders)+"/ "+str(len(self.getSimulator().getController().getWorkManager().getSelectedOrders()))+"\n"
            progress.value+=">>> Tardy orders: "+str(tardyorders)+", total lateness: "+str(totallateness)+"\n"
            
            progress.value+="writing the output "+"\n"
            self.getSimulator().getController().getWorkManager().writeDataOutPut("MILP",reportdict)
        except Exception as e:
                progress.value+="ERROR: in writing the output "+str(e)+"\n"
        

        return 
#########################################################################################################################

#####################################################################################################################################################        
    def selectJobs(self,milprun):

        minjobpermachine = 3
        progress = self.getProgress()
        try: 

            machinedict = dict()
            machinejobs = dict() # to check if every machine has some candidate jobs 

            for res in self.getSimulator().getController().getWorkManager().getResources():
                if res.getType() == "Machine":


                    var_str = 'ms_'+str(res.getName())
                    spanvar = self.MILPModel.NumVar(0,1000000,var_str)

                    self.getMachineDict()[res].setMakeSpanVar(spanvar)
                    self.MILPModel.Objective().SetCoefficient(self.getMachineDict()[res].getMakeSpanVar(),-1)
                    self.getMachineDict()[res].setMakeSpanCons(self.MILPModel.Constraint(0,0,var_str+'_cons'))
                    self.getMachineDict()[res].getMakeSpanCons().SetCoefficient(self.getMachineDict()[res].getMakeSpanVar(),-1)
                    
                    machinejobs[res] = [] # this dictionary\ keeps the jobs that are in the scheduling model 
                    machinedict[res] = [] # this dictionary keeps the jobs that can be in the scheduling model
            

            allschedulables = [j for j in self.getJobs() if j.isSchedulable() and len(j.getOperation().getAlternativeResources()) > 0]
            EDDordered = sorted(allschedulables,key=lambda x: x.getDeadLine(), reverse= False)


            self.SchedulableJobs = []; 
            nopredjobs = []; nopredscounted = 0

            for j in EDDordered:
                for mach in j.getOperation().getAlternativeResources():
                    machinedict[mach].append(j)
                directinsert = False
                
                if (min([len(machinejobs[mach]) for mach in j.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1 ) :
                    
                    directinsert = True
                else:
                    if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in j.getOperation().getAlternativeResources()]:
                        directinsert = True
                    
                if nopredscounted < self.direct_jobs+1000000*int(directinsert):
                    nopredjobs.append(j)
                    self.SchedulableJobs.append(j)
                    for mach in j.getOperation().getAlternativeResources():
                        machinejobs[mach].append(j)
                        
                    nopredscounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model. 

            progress.value+=" machine jobs after no-pred job selection:" +"\n"
            progress.value+=" nopredscounted: "+str(nopredscounted)+" <? "+str(self.direct_jobs)+"all no-pred: "+str(len(nopredjobs))+", all jobs: "+str(len(self.SchedulableJobs))+"\n"
           
            #for mach,joblist in machinejobs.items():
            #    progress.value+=" machine "+str(mach.getName())+" - jobs "+str(len(joblist))+"/"+str(len(machinedict[mach]))+"\n"
            
            
            onepredjobs = []; onepredcounted = 0
            for job in nopredjobs:
                successor = job.getSuccessortoSchedule()
                if successor!= None: 
                    
                    for mach in successor.getOperation().getAlternativeResources():
                        machinedict[mach].append(successor)
                    directinsert = False
                    if (min([len(machinejobs[mach]) for mach in successor.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1 ) :
                        directinsert = True
                    else:
                        if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in successor.getOperation().getAlternativeResources()]:
                            directinsert = True
                    
                    if onepredcounted < self.first_successors+1000000*int(directinsert):
                        onepredjobs.append(successor)
                        self.SchedulableJobs.append(successor)
                        for mach in successor.getOperation().getAlternativeResources():
                            machinejobs[mach].append(successor)
                        
                        onepredcounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model



            progress.value+=" machine jobs after 1-pred job selection:" +"\n"
            progress.value+=" onepredcounted: "+str(onepredcounted)+" <? "+str(self.first_successors)+", all 1-pred: "+str(len(onepredjobs))+", all jobs: "+str(len(self.SchedulableJobs))+"\n"
            #for mach,joblist in machinejobs.items():
            #    progress.value+=" machine "+str(mach.getName())+" - jobs "+str(len(joblist))+"/"+str(len(machinedict[mach]))+"\n"


            twopredjobs = []; twopredcounted = 0
            for job in onepredjobs:
                successor = job.getSuccessortoSchedule()
                if successor!= None: 
                    
                    for mach in successor.getOperation().getAlternativeResources():
                        machinedict[mach].append(successor)
                    directinsert = False
                    if (min([len(machinejobs[mach]) for mach in successor.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1  ) :
                        directinsert = True
                    else:
                        if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in successor.getOperation().getAlternativeResources()]:
                            directinsert = True
                    
                    if twopredcounted < self.second_successors+1000000*int(directinsert):
                        twopredjobs.append(successor)
                        self.SchedulableJobs.append(successor)
                        for mach in successor.getOperation().getAlternativeResources():
                            machinejobs[mach].append(successor)
                        twopredcounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model


                
            progress.value+=" machine jobs after 2-pred job selection:" +"\n"
            progress.value+=" twopredcounted: "+str(twopredcounted)+" <? "+str(self.second_successors)+", all 2-pred: "+str(len(twopredjobs))+", all jobs: "+str(len(self.SchedulableJobs))+"\n"
            
            #for mach,joblist in machinejobs.items():
                #progress.value+=" machine "+str(mach.getName())+" - jobs "+str(len(joblist))+"/"+str(len(machinedict[mach]))+"\n" 


            threepredjobs = []; threepredcounted = 0
            for job in twopredjobs:
                successor = job.getSuccessortoSchedule()
                if successor!= None: 
                    
                    for mach in successor.getOperation().getAlternativeResources():
                        machinedict[mach].append(successor)
                    directinsert = False
                    if (min([len(machinejobs[mach]) for mach in successor.getOperation().getAlternativeResources()]) < minjobpermachine - milprun + 1  ):
                        directinsert = True
                    else:
                        if "__export__.mrp_workcenter_68_8bff6631" in [mach.getID() for mach in successor.getOperation().getAlternativeResources()]:
                            directinsert = True
                    
                    if threepredcounted < self.third_successors+1000000*int(directinsert):
                        threepredjobs.append(successor)
                        self.SchedulableJobs.append(successor)
                        for mach in successor.getOperation().getAlternativeResources():
                            machinejobs[mach].append(successor)
                        threepredcounted+=(1-int(directinsert)) # count this job if it is not directly to insert in the model


                
            progress.value+=" machine jobs after 3-pred job selection:" +"\n"
            progress.value+=" 3predcounted: "+str(threepredcounted)+" <? "+str(self.third_successors)+", all 3-pred: "+str(len(threepredjobs))+", all jobs: "+str(len(self.SchedulableJobs))+"\n"
            
            #for mach,joblist in machinejobs.items():
            #    progress.value+=" machine "+str(mach.getName())+" - jobs "+str(len(joblist))+"/"+str(len(machinedict[mach]))+"\n"  




            tolerancecheck = False
            tolerances = []

            if tolerancecheck: 
                for mach in self.getMachines():
                    for jobtuple in mach.getJobStarts():
                        tolerances.append((jobtuple[0],self.checkRescheduleTolerance(jobtuple[0])))
                        
    
            tolerances.sort(key=lambda x: x[1], reverse=True)
    
            
            progress.value+=" >>> tolerances: "+str([(x[0].getName(),x[1]) for x in tolerances if x[1] > 50])+"\n"
            
        except Exception as e:
            progress.value+="ERROR: in finding jobstomatch "+str(e)+"\n" 
            

        return 
        

    def getSchedulableJobs(self):
        return self.SchedulableJobs
    def setSchedulableJobs(self,myli):
        self.SchedulableJobs = myli
        return

    def getProgress(self):
        return self.getSimulator().getController().getVisualManager().getmilpprogress()

#########################################################################################################################
######################################################################################################################
    def findMatchingEdges(self):

        progress = self.getProgress()
        self.resetRunEdges()
        
        for mach in self.getMachines():

            for shift in mach.getMyShifts():
                for timepeiod,edgevarlist in mach.getMatchingEdgesDict()[shift].items():
                    edgevarlist.clear()
                    
            mach.getMatches().clear()
   
        try: 
 
            for job in self.getSchedulableJobs():
                 # sum(x_jm) <= 1
                job.setMILPConstraint(self.MILPModel.Constraint(0,1,job.getProduct().getPN()+"_"+job.getOperation().getName()+"_"+str(job.getID())+'_cons'))
                job.setPrecedenceConstraint(None); job.setPrecedenceConstraint2(None); 
                job.getMyMatches().clear()
                job.getMatchEdgesDict().clear()
                job.setScheduledVar(self.MILPModel.IntVar(0.0,1,'Sch_'+str(job.getID())+" "+str(job.getOperation().getDemand().getID())))  # A_{j})
                job.setScheduledConstraint(self.MILPModel.Constraint(0,0,'Job_'+str(job.getID())+'_schcons')) # A_j == sum_m(x_mj)
                job.getScheduledConstraint().SetCoefficient(job.getScheduledVar(),1)

                #self.MILPModel.Objective().SetCoefficient(job.getScheduledVar(),self.bigM)

            
                ### precedence constraints
                if job.getSuccessortoSchedule()!= None:
                    # if job has sucessor in the model..
                    if job.getSuccessortoSchedule() in self.getSchedulableJobs():
                        cons_str = job.getProduct().getPN()+"_"+job.getOperation().getName()+"_"+str(job.getID())

                         #sum(x_mj') <= sum(x_mj) for j -> j'
                        job.setPrecedenceConstraint(self.MILPModel.Constraint(-1,self.epsilon,cons_str+'_preccons1'))

                         # sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})+M*(1-sum(x_j'm))  for j -> j'
                        job.setPrecedenceConstraint2(self.MILPModel.Constraint(0,self.bigM,cons_str+'_preccons2'))
                        
 
                ####  CHECK MACHINES FOR THE JOB:  SCHEDULE: SLOT - [JOB] - SLOT - [JOB] 
                ##  The following code searches slots for fitting the job process time

                start_LB = job.getEarliestStart(self.getSchedulableJobs())  

                startTimes = [start_LB] 
                starttime_intervals = 4

                #progress.value+= ">>>>>>>>> Job "+" ("+str(job.getProduct().getPN())+",Opr "+str(job.getOperation().getName())+", startLB "+str(start_LB)+"\n"
                 

                if job.getPredecessortoSchedule() != None:
                    job_predecessor = job.getPredecessortoSchedule()
          
                    if job_predecessor in self.getSchedulableJobs(): 

                        comp_list = sorted([e.getCompletion() for e in job_predecessor.getMyMatches()])

                        #progress.value+="**** number pred comp's "+str(len(comp_list))+"\n" 

                
                        if len(comp_list) > 0:

                            startTimes.clear()
                            start_increment = int((comp_list[-1] - comp_list[0])/starttime_intervals)+1
                           
                            startTimes.append(min(comp_list))
                            all_comps = len(comp_list)
                            
                            for strt in range(1,starttime_intervals+2):

                                curr_index = min(all_comps-1,int(max((strt/(starttime_intervals+1))*all_comps,1))+1)
              
                                if curr_index >= len(comp_list):
                                    break
                                startTimes.append(comp_list[curr_index])
                              

                            #for predmach,comptimes in job_predecessor.getMatchEdgesDict().items():
                            #    progress.value+="****   pred comp's at machine "+str(predmach.getMachine().getName())+", comp times "+str(comptimes)+"\n"
    
   
                            #progress.value+="****   startLB "+str(start_LB)+", minpredcomp "+str(min(comp_list))+", maxpredcomp "+str(max(comp_list))+", list: "+str(startTimes)+"\n"
    
                            
                            for mach in job.getOperation().getAlternativeResources(): 
                                if mach.getID() == "__export__.mrp_workcenter_68_8bff6631": # OUTSourced machines are excluded
                                    comp_list = sorted([e.getCompletion() for e in job_predecessor.getMyMatches()])
                                    #progress.value+="****   Outsource job pred completions: "+str(comp_list)+"\n"
                          
                            
                            if len(job_predecessor.getMyMatches()) > 0:
                                earliest_pred_comp = min([e.getCompletion() for e in job_predecessor.getMyMatches()])
                                if earliest_pred_comp > start_LB:
                                    #progress.value+="****    start_LB was "+str(start_LB)+" < earliest_pred_comp: "+str(earliest_pred_comp)+"\n"
                                    start_LB = earliest_pred_comp

                        #progress.value+="**** len start times "+str(len(startTimes))+"\n" 

                #progress.value+= ">>>>>>>>> Job "+" ("+str(job.getProduct().getPN())+",Opr "+str(job.getOperation().getName())+", startLB "+str(start_LB)+", start times: "+str(startTimes)+"\n"

             
                edges_per_start = self.getJobVarLimit()/len(startTimes)

                for start_Time in startTimes:
                    machine_edges = 0
                    if len(job.getOperation().getAlternativeResources()) > 0:
                        machine_edges = edges_per_start/len(job.getOperation().getAlternativeResources())
    
                    if len(startTimes)>0:
                        self.checkJobMachines(job,start_Time,machine_edges)

            for job in self.getSchedulableJobs():
                self.MILPModel.Objective().SetCoefficient(job.getScheduledVar(),self.bigM*(1+5*self.givePrecedenceDegree(job)))
                
                    
         
        except Exception as e:
            progress.value+="ERROR: in find matches "+str(e)+"\n"
        

        return 
        
#______________________________________________________________________
    def getSlotShifts(self,mymach,currentshift,schtuple):

        currentslotshifts = []
    
                                # collect shifts in the current slot
        currentslotshifts.append(currentshift) 
                                
        shftind = mymach.getMyShifts().index(currentshift)+1
        if shftind < len(mymach.getMyShifts()):
            curr_shift = mymach.getMyShifts()[shftind]
                                        
            while (curr_shift.getStartTime() < schtuple[1][0].getStartTime()):
                 currentslotshifts.append(curr_shift)
                 shftind+=1
                 curr_shift = mymach.getMyShifts()[shftind]
                                                   
            
        if schtuple[0][0] != schtuple[1][0]:
            if currentshift != schtuple[1][0]:
                  currentslotshifts.append(schtuple[1][0]) 
                               


        return currentslotshifts
#_______________________________________________________________________
######################################################################################################################

    def checkJobMachines(self,job,start_LB,machine_edges):


        for mach in job.getOperation().getAlternativeResources(): 
            mymach = self.getMachineDict()[mach]
                    
                           
            currentshift = mymach.getMyShifts()[0]; slotstart = currentshift.getStartTime() # initial slot start
            currentslotshifts = []
    
                            # go through the schedule of the machine, in the slots between scheduled jobs
            for schid in range(len(mymach.getSchedule())):

                if mach.getID() == "__export__.mrp_workcenter_68_8bff6631": # OUTSourced machines are excluded
                    break
        
                schtuple = mymach.getSchedule()[schid] # ((startshift,starttime),(endshift,completion))
        
                if  start_LB > schtuple[1][1]:
                    slotstart = schtuple[1][1]; currentshift = schtuple[1][0] 
                    continue
                                        
                    timelength = mymach.getTimeLength(slotstart,schtuple[0][1]) # available time in the slot  
            
                    if timelength < job.getProcessTime(): 
                        continue
                                        
                    currentslotshifts = self.getSlotShifts(mymach,currentshift,schtuple)
                    self.findSlotEdges(mymach,mach,job,timelength,currentslotshifts,slotstart,schtuple[0][1],machine_edges)
                       
                    slotstart = schtuple[1][1]; currentshift = schtuple[1][0]  
    
                    # here outsource machine get its edges as well\


            slotstart = max(slotstart,start_LB)
                    
            timelength = mymach.getTimeLength(slotstart,mymach.getMyShifts()[-1].getEndTime())

    
            if timelength >= job.getProcessTime():
                currentslotshifts = []
                shftind = mymach.getMyShifts().index(currentshift)
                curr_shift = mymach.getMyShifts()[shftind] 
                while shftind < len(mymach.getMyShifts()):
                    currentslotshifts.append(curr_shift)
                    shftind+=1
                    if (shftind < len(mymach.getMyShifts())):
                         curr_shift = mymach.getMyShifts()[shftind]
                self.findSlotEdges(mymach,mach,job,timelength,currentslotshifts,slotstart,mymach.getMyShifts()[-1].getEndTime(),machine_edges)

  
        return 
#######################################################################################################################
    def givePrecedenceDegree(self,job):
        degree = 0

        current_job  = job 

        while current_job != None:

            pred_tosch =  current_job.getPredecessortoSchedule()
            current_job = None
            
            if pred_tosch != None:
                job_predecesor = pred_tosch
                if job_predecesor in self.getSchedulableJobs():        
                    degree+=1
                    current_job = job_predecesor

        return degree 
######################################################################################################################
######################################################################################################################
    
    def findSlotEdges(self,mymach,mach,job,slotlength,currentslotshifts,slotstart,jobschstart,edge_limit):

        progress = self.getProgress()
        currentincrement = self.getMatchingTimeGranularity()

        #progress.value+= "slotedges to be found.. "+(job.getProduct().getPN()+", opr: "+job.getOperation().getName()+",  id: "+str(job.getID()))+", mach : "+str(mach.getName())+" \n"

        try: 

            nr_edges = 0
                        
            for shiftid in range(len(currentslotshifts)):

    
                slotshift = currentslotshifts[shiftid]
                currentstart = max(slotstart,slotshift.getStartTime())

 
                if slotshift.getShiftNo() == 3:
                    continue
             
                if slotshift.getDay() < job.getOperation().getDemand().getReleaseDate():
                    continue

                if nr_edges > edge_limit:
                    break
                
                #currentincrement = (1+int(shiftid>0))*currentincrement
        
                while currentstart <= min(slotshift.getEndTime(),jobschstart):

                    edgecongestion = False
                    SlotEdgesDict = mymach.getMatchingEdgesDict()[slotshift]
                    for slottimes,varlist in SlotEdgesDict.items():
                        if (currentstart <= slottimes[1]) and ( slottimes[0] <= currentstart):
                            if len(varlist) > self.getperiodvarlimit()*(1.0+self.givePrecedenceDegree(job)/5):
                                edgecongestion = True
                                break
                    

                    if not edgecongestion:
                        funcreturn = self.checkFeasibility(mymach,slotlength,currentslotshifts,slotshift,currentstart,job)

                        if mymach in job.getMatchEdgesDict():
                            if funcreturn[1] in job.getMatchEdgesDict()[mymach]:
                                funcreturn = (False,None,None)
                    else:
                        funcreturn = (False,None,None)

                    
                        
                    # (True/False,completion,shiftfteuse)  
                    if funcreturn[0]:

                        self.increaseRunEdges()

                        if mymach not in job.getMatchEdgesDict():
                            job.getMatchEdgesDict()[mymach] = []
                        
                        job.getMatchEdgesDict()[mymach].append(funcreturn[1])
                        nr_edges+=1
                        mymatch = MatchVar(mymach,job,currentstart,slotshift,funcreturn[1])
                        var_str = 'x_'+str(mach.getMachineCode())+'_'+str(job.getID())+" "+str(job.getOperation().getDemand().getID())+" "+str(len(job.getMyMatches()))
                        matchvar = self.MILPModel.IntVar(0.0,1,var_str)  # x_{m,j}

                        # Now insert the matching edge into edgevarlists of time periods.  
                        currenttime = currentstart
                        for currshift in currentslotshifts:

                            if  funcreturn[1] < currshift.getStartTime():
                                break

                            if currenttime > currshift.getEndTime():
                                continue
                                
                            currenttime = max(currenttime,currshift.getStartTime())
                            SlotEdgesDict = mymach.getMatchingEdgesDict()[currshift]
                            
                            for slottimes,varlist in SlotEdgesDict.items():
                                if (currenttime < slottimes[1]) and ( slottimes[0] < funcreturn[1]):
                                    varlist.append(mymatch)
  
                                currenttime= max(slottimes[1],currenttime)
                                if currenttime > funcreturn[1]:
                                    break


                        job.getMILPConstraint().SetCoefficient(matchvar,1) # sum_{m}(x_mj) <= 1
                        job.getScheduledConstraint().SetCoefficient(matchvar,-1) # delta_j <= sum_{m}(x_mj}
                    
                        
                        if job.getPrecedenceConstraint() != None:
                            # sum(x_j'm) <= sum(x_jm)+eps for j -> j'
                            job.getPrecedenceConstraint().SetCoefficient(matchvar,-1) 
                             # sum(c_{jm}x_{jm}) <= sum(st_{j'm}x_{j'm})+M*(1-sum(x_j'm))   for j -> j'
                            job.getPrecedenceConstraint2().SetCoefficient(matchvar,funcreturn[1])

                            
                        if job.getPredecessortoSchedule() != None:
                            if job.getPredecessortoSchedule() in self.getSchedulableJobs():                
                                if job.getPredecessortoSchedule().getPrecedenceConstraint() != None:         
                                    job.getPredecessortoSchedule().getPrecedenceConstraint().SetCoefficient(matchvar,1)
                                    job.getPredecessortoSchedule().getPrecedenceConstraint2().SetCoefficient(matchvar,(self.bigM-currentstart))
                          

                       
                        for shifttuple in funcreturn[2].items():
                            mymatch.getShiftUse()[shifttuple[0]] = shifttuple[1]
                            if shifttuple[0].getShiftNo() != 3: 
                                if mach.getProcessType() == "Metal forming":
                                    shifttuple[0].getMFCapconstraint().SetCoefficient(matchvar,mach.getOperatingEffort()*(shifttuple[1]))
                                if mach.getProcessType() == "Benchwork":
                                    shifttuple[0].getBWCapconstraint().SetCoefficient(matchvar,mach.getOperatingEffort()*(shifttuple[1]))
                                
                        mymach.getMatches().append(mymatch)
                        job.getMyMatches().append(mymatch)
                        mymatch.setMILPVar(matchvar)

                        
                        if mach.getID() == "__export__.mrp_workcenter_68_8bff6631":
                            if self.MILPRound == -1: 
                                progress.value+= ">>>>>>>>> Outsource Edge "+" ("+str(mymatch.getJob().getProduct().getPN())+"):  "+str(mymatch.getStart())+"-"+str(mymatch.getCompletion())+", mach: "+str(mymatch.getMachine().getMachine().getName())+"\n"
                            if not job.getPredecessortoSchedule() in self.getSchedulableJobs():
                                return
                 
                    currentstart+=currentincrement

        except Exception as e:
            progress.value+="ERROR: in finding slot edges "+str(e)+"\n"

        return
################################################################################################################################       
    def checkConflicts(self):

        try: 
            for mach in self.getMachines():

                confid = 0
                progress = self.getProgress()
        
                startordered = sorted(mach.getMatches(),key=lambda x: x.getStart(), reverse= False)
                completionordered = sorted(mach.getMatches(),key=lambda x: x.getCompletion(), reverse= False)


                if mach.getMachine().getID() != "__export__.mrp_workcenter_68_8bff6631":
                    for matchid in range(len(mach.getMatches())):
                        mymatch = mach.getMatches()[matchid]
                        confcons = None
                        for matchid2 in range(matchid+1,len(mach.getMatches())):      
                            mymatch2 = mach.getMatches()[matchid2]
            
                            # st2 >= cp1 or cp2 <= st1 
                            if (mymatch.getCompletion() <= mymatch2.getStart()) or (mymatch2.getCompletion() <= mymatch.getStart()) :
                                continue
             
                            if confcons == None:
                                confcons = self.MILPModel.Constraint(0,1,mach.getMachine().getName()+'_'+mymatch.getJob().getOperation().getName()+"_"+str(confid)+'_conf')
                                confcons.SetCoefficient(mymatch.getMILPVar(),1)
                                confid+=1
                            else:
                                confcons.SetCoefficient(mymatch2.getMILPVar(),1)
                                
            
                #progress.value+="Conflict constraints: mach "+str(mach.getMachine().getName())+": "+str(confid)+"\n"
        except Exception as e:
            progress.value+="ERROR: in conf constraints "+str(e)+"\n"


        return 
#############################################################################
############################################################################
    def solveProblem(self):


        progress = self.getProgress()
        
        nrscheduled = 0

        if self.writeMILP: 
            try: 
                mystring = self.MILPModel.ExportModelAsLpFormat(False)
                filename = 'MILP-model_'+str(self.MILPRound)+'.txt'
                textfile = open(filename, 'w')
                textfile.write(mystring)
                textfile.close()

            except Exception as e:
                progress.value+="ERROR: in model saving "+str(e)+"\n"
                


        try: 
            self.MILPModel.set_time_limit(self.timelimitsecs*1000) 
            solverParams = pywraplp.MPSolverParameters()  
            solverParams.SetDoubleParam(solverParams.RELATIVE_MIP_GAP,self.optimalitygap)
            start = timer()
            status = self.MILPModel.Solve(solverParams)
            end = timer()
           
    
            StatusText = ''
            nrsolutions = 0
            
    
          
            if status == pywraplp.Solver.OPTIMAL:
                nrsolutions+=1
              
                #progress.value+=" Model solved in "+str(round(end-start,2))+' secs, Optimal Objective value = '+str(round(self.MILPModel.Objective().Value(),2))+"\n"
                StatusText = 'Optimal'
            if status == pywraplp.Solver.INFEASIBLE:
                StatusText = 'Infeasible'
            if status == pywraplp.Solver.FEASIBLE:
                StatusText = 'Feasible'
                #progress.value+=" Model solved in "+str(round(end-start,2))+' secs,  Objective value = '+str(self.MILPModel.Objective().Value())+"\n"
                count = 1
                while self.MILPModel.NextSolution(): 
                    nrsolutions+=1
                    if nrsolutions == 1:
                        nrscheduled+=self.readSolution()
                    
             
            if (status == pywraplp.Solver.UNBOUNDED):
                StatusText = 'Unbounded'
            if (status == pywraplp.Solver.ABNORMAL): 
                StatusText = 'Abnormal'
            if (status == pywraplp.Solver.NOT_SOLVED): 
                StatusText = 'Not solved'
    
            #progress.value+="Model: #variables ="+str(self.MILPModel.NumVariables())+', constraints ='+str(self.MILPModel.NumConstraints())+"\n"

            if nrsolutions > 1: 
                progress.value+= "Status: "+StatusText+", no solutions: "+str(nrsolutions)+"\n"
    
            #progress.value+="Solution time: "+str(round(time.time()-start_time,2))+" secs. \n"

            if StatusText ==  'Optimal':
                nrscheduled+=self.readSolution()

            if StatusText in ['Optimal','Feasible']:
                progress.value+=" Model solved ("+StatusText+") in "+str(round(end-start,2))+' secs,  Objective value = '+str(round(self.MILPModel.Objective().Value(),2))+", scheduled jobs: "+str(nrscheduled)+"\n"
                progress.value+="____________________________________________________________________"+"\n"
                

        except Exception as e:
            progress.value+="ERROR: in model solving "+str(e)+"\n"

        return nrscheduled
#################################################################################################################################################
    def readSolution(self):

        progress = self.getProgress()  

        debugjobs = []

        try: 
            nrscheduled = 0
            #for job in self.getSchedulableJobs():

               
                #for mymatch in job.getMyMatches():
                    #progress.value+= "Match ("+str(mymatch.getJob().getProduct().getPN())+"):  "+str(mymatch.getStart())+"-"+str(mymatch.getCompletion())+", mach: "+str(mymatch.getMachine().getMachine().getName())+"\n"
                    #if mymatch.getMILPVar().solution_value() > 0.5:
                        #progress.value+= "Scheduled "+str(job.getMyMatches().index(mymatch))+" Job("+str(mymatch.getJob().getProduct().getPN())+"):  "+str(mymatch.getStart())+"-"+str(mymatch.getCompletion())+", mach: "+str(mymatch.getMachine().getMachine().getName())+"\n"
                        #succ = job.getSuccessortoSchedule()
                        #if succ!= None:
                            #for succmatch in succ.getMyMatches():
                                #progress.value+= ">> SuccMatch "+str(succmatch.getJob().getProduct().getPN())+"):  "+str(succmatch.getStart())+"-"+str(succmatch.getCompletion())+", mach: "+str(succmatch.getMachine().getMachine().getName())+"\n"
                                #if succmatch.getMILPVar().solution_value() > 0.5:
                                     #progress.value+= ">> Successor Job("+str(succmatch.getJob().getProduct().getPN())+"):  "+str(succmatch.getStart())+"-"+str(succmatch.getCompletion())+", mach: "+str(succmatch.getMachine().getMachine().getName())+"\n"
                            #succ_succ = succ.getSuccessortoSchedule()
                            #if succ_succ != None:
                                #for succ_succ_match in succ_succ.getMyMatches():
                                    #progress.value+= ">> Succ-Succ Match "+str(succ_succ_match.getJob().getProduct().getPN())+"):  "+str(succ_succ_match.getStart())+"-"+str(succ_succ_match.getCompletion())+", mach: "+str(succ_succ_match.getMachine().getMachine().getName())+"\n"
                                    #if succ_succ_match.getMILPVar().solution_value() > 0.5:
                                        #progress.value+= ">> Successor-Successor Job("+str(succ_succ_match.getJob().getProduct().getPN())+"):  "+str(succ_succ_match.getStart())+"-"+str(succ_succ_match.getCompletion())+", mach: "+str(succ_succ_match.getMachine().getMachine().getName())+"\n"
                                
                                         
                                
                            
                        
                         
        
            
            #progress.value+= "Reading solution..."+"\n"
            for mach in self.getMachines():
                machschs = 0
                for mymatch in mach.getMatches():
                    
                    if mymatch.getMILPVar().solution_value() > 0.5:
                        nrscheduled+=1
                        machschs+=1
                        #progress.value+= "Selected variable: "+str(mymatch.getMILPVar().name())+", job edges: "+str(len(mymatch.getJob().getMyMatches()))+"\n"
                        #progress.value+= ">>>>>>>>> Edge "+" ("+str(mymatch.getJob().getProduct().getPN())+"):  "+str(mymatch.getStart())+"-"+str(mymatch.getCompletion())+", mach: "+str(mymatch.getMachine().getMachine().getName())+"\n"
                        #progress.value+= "start: "+str(self.convertSimTimeToDate(mymatch.getStart()))+", completion: "+str(self.convertSimTimeToDate(mymatch.getCompletion()))+"\n"
                        #progress.value+= "start: "+str(mymatch.getStart())+", completion: "+str(mymatch.getCompletion())+"\n"



                        if mymatch.getJob().getPredecessortoSchedule() != None:
                            job_predecessor = mymatch.getJob().getPredecessortoSchedule()
    
                    
                            if job_predecessor in self.getSchedulableJobs(): 

                                own_comp_list = sorted([(e.getMachine().getMachine().getName(),e.getCompletion()) for e in mymatch.getJob().getMyMatches()], key = lambda x: x[1])
                               
                                sel_list = [(e.getMachine().getMachine().getName(),e.getStart(),e.getCompletion()) for e in job_predecessor.getMyMatches() if e.getMILPVar().solution_value() > 0.5]

                                #for predmach,comptimes in job_predecessor.getMatchEdgesDict().items():
                                #    progress.value+="****   pred comp's at machine "+str(predmach.getMachine().getName())+", comp times "+str(comptimes)+"\n"
    


                                earliest_pred_comp = min([e.getCompletion() for e in job_predecessor.getMyMatches()])

                                #progress.value+="**** earliest pred completion: "+str(earliest_pred_comp)+"\n"
                             
                                #progress.value+="**** job pred completion: "+str(sel_list)+"\n"

                                #for predmach,comptimes in mymatch.getJob().getMatchEdgesDict().items():
                                #    progress.value+="****  OWN at machine "+str(predmach.getMachine().getName())+", comp times "+str(comptimes)+"\n"
    
                               
                      


                        
                        currshift = mymatch.getStartShift()
                        while currshift.getEndTime() < mymatch.getCompletion():
                            currshift = currshift.getNext()

                        mymatch.getJob().getOperation().setStart(self.convertSimTimeToDate(mymatch.getStart()))
                        mymatch.getJob().getOperation().setCompletion(self.convertSimTimeToDate(mymatch.getCompletion()))
                       
                        mymatch.getJob().getOperation().setProcessMachine(mach.getMachine())
                        mymatch.getJob().setSelectedMatch(mymatch)
                        mach.getSchedule().append(((mymatch.getStartShift(),mymatch.getStart()),(currshift,mymatch.getCompletion())))
                        mach.getJobStarts().append((mymatch.getJob(),mymatch.getStart()))

                        mymatch.getJob().setStart(mymatch.getStart())
                        mymatch.getJob().setCompletion(mymatch.getCompletion())
                        mymatch.getJob().setScheduled()

                        processmachine = mach.getMachine()

                        #if processmachine.getProcessType() in  ["Metal forming","Benchwork"]:
                            #progress.value+= " Match selected at machine  "+str(processmachine.getName())+", job "+str(mymatch.getJob().getOperation().getName())+"\n"
                            
                            #for usetuple in mymatch.getShiftUse().items():
                            #    usetuple[0].getFTEUse()[processmachine.getProcessType()]+=processmachine.getOperatingEffort()*usetuple[1]

                        #self.scheduleJob(mymatch.getJob(),mymatch.getStart(),mymatch.getCompletion(),mach)
    
                mach.getSchedule().sort(key=lambda x:x[0][1], reverse=False)
                mach.getJobStarts().sort(key=lambda x: x[1], reverse=False)

                if self.MILPRound == -1:
                    progress.value+= "Schedule of mach: "+mach.getMachine().getName()+"\n"
                    for schid in range(len(mach.getJobStarts())):
                        schtuple = mach.getSchedule()[schid]; starttuple = mach.getJobStarts()[schid]
                        
                        progress.value+= "Job: "+starttuple[0].getProduct().getPN()+" ("+str(self.convertSimTimeToDate(schtuple[0][1]))+"-"+str(self.convertSimTimeToDate(schtuple[1][1]))+"), d: "+str(starttuple[0].getDeadLine())+", p: "+str(starttuple[0].getOperation().getRandVar().sampleValue())+"\n"

               
                if self.MILPRound == -1:
                    progress.value+=" > Matching edges of machine "+mach.getMachine().getName()+"\n"
                    if mymatch.getStartShift() in mach.getMatchingEdgesDict():
                        edgedict = mach.getMatchingEdgesDict()[mymatch.getStartShift()]
                        if sum([len(edgevarlist) for timeperiod,edgevarlist in edgedict.items()]) > 0:
                            progress.value+=" >>   Shift: "+mymatch.getStartShift() .printShift(self)+"\n"
                            progress.value+=" >>>    Edges"+str([str(timeperiod)+":"+str([e.getJob().getProduct().getPN()+"("+str(e.getJob().getProcessTime())+")" for e in edgevarlist]) for timeperiod,edgevarlist in edgedict.items() if len(edgevarlist) > 0])+"\n" 
                unscheduleds = [job for job in self.getSchedulableJobs() if not job.isScheduled()]

            #progress.value+= "Scheduled Jobs: "+str(nrscheduled)+"\n"

            #for job in unscheduleds:
                #progress.value+= "Unscheduled Job: "+job.getProduct().getPN()+", opr: "+job.getOperation().getName()+" - "+str(job.getOperation().getDemand().getID())+", p: "+str(job.getProcessTime())+"\n"

                
                
                 
        except Exception as e:
            progress.value+="ERROR: in reading the solution "+str(e)+"\n"

        return nrscheduled

