
We have a stack space with different states.
Those states are generators asking for certain tokens and storing the results.
All token that are in between two tokens will be stored 


   pre              post
___________      _________
aber bitte `code` mit rama
            ^^^^
           inside


1. Wir starten in state0

pre -> state0

2. Wir treffen auf backticks wir wechseln zu state1 mit backtick als reentry

inside -> state1

3. Damit exited state1

Result von state1 -> state0

4. state0 übernimmt wieder

post -> state0


## So we need 3 stacks

state_stack:
    Defines which generator is currently waiting to exit. Each state defines reentry tokens.
    As well as tokens that might occur inside of it.

result_stack:
    Defines which tokens we were able to get. If a reentry token is found we pop that stack and give it to the state

token_stack:
    Defines all tokens in a scope, we need to cache this as otherwise we don't know anything about the ones
    we need to match when an inner token exits

We reach the end of parsing when there's no more stuff to be parsed, in which case we can end the state_stack one by one.
With an empty reentry.
